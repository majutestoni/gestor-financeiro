from __future__ import annotations

from datetime import date
from decimal import Decimal
import os
from typing import Any

from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

from gerenciador_financeiro import installments
from gerenciador_financeiro.models import Gasto, Investimento, Receita

load_dotenv()


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset="utf8mb4",
        collation="utf8mb4_general_ci",
    )


def _year_bounds(year: int | str) -> tuple[str, str]:
    year_int = int(year)
    return f"{year_int}-01-01", f"{year_int + 1}-01-01"


def _fetch_all_dict(query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    conn = None
    try:
        conn = get_connection()
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(f"Erro ao consultar MySQL: {exc}") from exc
    finally:
        if conn and conn.is_connected():
            conn.close()


def _execute_write(query: str, params: tuple[Any, ...]) -> None:
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(query, params)
        conn.commit()
    except Error:
        if conn and conn.is_connected():
            conn.rollback()
        raise
    finally:
        if conn and conn.is_connected():
            conn.close()


def _execute_many(query: str, params_list: list[tuple[Any, ...]]) -> int:
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.executemany(query, params_list)
        conn.commit()
        return len(params_list)
    except Exception:
        if conn and conn.is_connected():
            conn.rollback()
        raise
    finally:
        if conn and conn.is_connected():
            conn.close()


def criar_tabelas() -> None:
    sql_receitas = """
    CREATE TABLE IF NOT EXISTS receitas (
        id INT AUTO_INCREMENT PRIMARY KEY,
        data DATE NOT NULL,
        descricao VARCHAR(150),
        ativo VARCHAR(80) NOT NULL,
        tipo VARCHAR(60) NOT NULL,
        valor DECIMAL(12, 2) NOT NULL
    ) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci
    """

    sql_gastos = """
    CREATE TABLE IF NOT EXISTS gastos (
        id INT AUTO_INCREMENT PRIMARY KEY,
        data DATE NOT NULL,
        descricao VARCHAR(150) NOT NULL,
        categoria VARCHAR(80) NOT NULL,
        valor DECIMAL(12, 2) NOT NULL
    ) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci
    """

    sql_investimentos = """
    CREATE TABLE IF NOT EXISTS investimentos (
        id INT AUTO_INCREMENT PRIMARY KEY,
        data DATE NOT NULL,
        ativo VARCHAR(80) NOT NULL,
        classe VARCHAR(80) NULL,
        valor_unitario DECIMAL(12, 2) NOT NULL,
        quantidade DECIMAL(12, 4) NOT NULL,
        valor_total DECIMAL(12, 2) NOT NULL
    ) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci
    """
    SQL_ANOTACOES = """
        CREATE TABLE IF NOT EXISTS anotacoes (
            id INT AUTO_INCREMENT PRIMARY KEY,
            vinculo_tipo VARCHAR(20) NOT NULL DEFAULT 'GERAL',
            vinculo_valor VARCHAR(120) NULL,
            titulo VARCHAR(140) NOT NULL,
            conteudo TEXT NOT NULL,
            fixada TINYINT(1) NOT NULL DEFAULT 0,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_anotacoes_vinculo (vinculo_tipo, vinculo_valor)
        ) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci
        """

    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(sql_receitas)
            cursor.execute(sql_gastos)
            cursor.execute(sql_investimentos)
            cursor.execute(SQL_ANOTACOES)
        conn.commit()
    except Error as exc:
        if conn and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Erro ao criar tabelas: {exc}") from exc
    finally:
        if conn and conn.is_connected():
            conn.close()


def listar_receitas() -> list[Receita]:
    query = """
        SELECT id, data, descricao, ativo, tipo, valor
        FROM receitas
        ORDER BY data DESC, id DESC
    """
    rows = _fetch_all_dict(query)
    return [Receita.from_row(row) for row in rows]


def listar_gastos() -> list[Gasto]:
    query = """
        SELECT id, data, descricao, categoria, valor
        FROM gastos
        ORDER BY data DESC, id DESC
    """
    rows = _fetch_all_dict(query)
    return [Gasto.from_row(row) for row in rows]


def listar_investimentos() -> list[Investimento]:
    query = """
        SELECT id, data, ativo, classe, valor_unitario, quantidade, valor_total
        FROM investimentos
        ORDER BY data DESC, id DESC
    """
    rows = _fetch_all_dict(query)
    return [Investimento.from_row(row) for row in rows]


def listar_gastos_mes(year: int | str) -> list[dict[str, Any]]:
    year_start, year_end = _year_bounds(year)
    query = """
        SELECT
            DATE_FORMAT(g.data, '%Y-%m') AS mes,
            MONTH(g.data) AS mes_num,
            g.categoria,
            SUM(g.valor) AS total,
            COUNT(*) AS qtd_lancamentos
        FROM gastos AS g
        WHERE g.data >= %s
            AND g.data < %s
        GROUP BY
            DATE_FORMAT(g.data, '%Y-%m'),
            MONTH(g.data),
            g.categoria
        ORDER BY
            mes ASC,
            total DESC
    """
    return _fetch_all_dict(query, (year_start, year_end))


def listar_receitas_mes(year: int | str) -> list[dict[str, Any]]:
    year_start, year_end = _year_bounds(year)
    query = """
        SELECT
            DATE_FORMAT(r.data, '%Y-%m') AS mes,
            MONTH(r.data) AS mes_num,
            r.ativo,
            SUM(r.valor) AS total,
            COUNT(*) AS qtd_lancamentos
        FROM receitas AS r
        WHERE r.data >= %s
            AND r.data < %s
        GROUP BY
            DATE_FORMAT(r.data, '%Y-%m'),
            MONTH(r.data),
            r.ativo
        ORDER BY
            mes ASC,
            total DESC
    """
    return _fetch_all_dict(query, (year_start, year_end))


def listar_investimentos_mes(year: int | str) -> list[dict[str, Any]]:
    year_start, year_end = _year_bounds(year)
    query = """
        SELECT
            DATE_FORMAT(i.data, '%Y-%m') AS mes,
            MONTH(i.data) AS mes_num,
            i.ativo,
            COALESCE(NULLIF(TRIM(i.classe), ''), 'Sem classe') AS classe,
            SUM(i.valor_total) AS total,
            SUM(i.quantidade) AS qtd_total,
            COUNT(*) AS qtd_lancamentos
        FROM investimentos AS i
        WHERE i.data >= %s
            AND i.data < %s
        GROUP BY
            DATE_FORMAT(i.data, '%Y-%m'),
            MONTH(i.data),
            i.ativo,
            COALESCE(NULLIF(TRIM(i.classe), ''), 'Sem classe')
        ORDER BY
            mes ASC,
            total DESC
    """
    return _fetch_all_dict(query, (year_start, year_end))


def insert_income(
    date_register: date,
    description: str,
    asset: str,
    type_register: str,
    amount: float | Decimal,
) -> None:
    query = """
        INSERT INTO receitas (data, descricao, ativo, tipo, valor)
        VALUES (%s, %s, %s, %s, %s)
    """
    params = (
        date_register,
        description.strip(),
        asset.strip().upper(),
        type_register.strip().upper(),
        float(amount),
    )
    _execute_write(query, params)


def insert_expense(
    date_register: date,
    description: str,
    category: str,
    amount: float | Decimal,
) -> None:
    query = """
        INSERT INTO gastos (data, descricao, categoria, valor)
        VALUES (%s, %s, %s, %s)
    """
    params = (
        date_register,
        description.strip(),
        category.strip(),
        float(amount),
    )
    _execute_write(query, params)


def insert_investiment(
    date_register: date,
    asset: str,
    class_investment: str,
    amount_unity: float | Decimal,
    quantity: int | float | Decimal,
    amount: float | Decimal,
) -> None:
    query = """
        INSERT INTO investimentos (data, ativo, classe, valor_unitario, quantidade, valor_total)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    params = (
        date_register,
        asset.strip().upper(),
        class_investment.strip() if class_investment else None,
        float(amount_unity),
        float(quantity),
        float(amount),
    )
    _execute_write(query, params)


def _search_distinct(table: str, column: str, term: str = "", limit: int = 20) -> list[str]:
    conn = None
    try:
        conn = get_connection()
        with conn.cursor(buffered=True) as cursor:
            cleaned = term.strip()
            safe_limit = max(1, int(limit))

            if cleaned:
                cursor.execute(
                    f"""
                    SELECT DISTINCT {column}
                    FROM {table}
                    WHERE UPPER({column}) LIKE %s
                        AND {column} IS NOT NULL
                        AND TRIM({column}) != ''
                    ORDER BY {column}
                    LIMIT %s
                    """,
                    (f"%{cleaned.upper()}%", safe_limit),
                )
            else:
                cursor.execute(
                    f"""
                    SELECT DISTINCT {column}
                    FROM {table}
                    WHERE {column} IS NOT NULL
                        AND TRIM({column}) != ''
                    ORDER BY {column}
                    LIMIT %s
                    """,
                    (safe_limit,),
                )

            if not cursor.with_rows:
                return []

            rows = cursor.fetchall()
            return [row[0] for row in rows if row and row[0]]
    finally:
        if conn and conn.is_connected():
            conn.close()


def search_assets(term: str = "", limit: int = 20) -> list[str]:
    return _search_distinct("receitas", "ativo", term=term, limit=limit)


def search_assets_investiment(term: str = "", limit: int = 20) -> list[str]:
    return _search_distinct("investimentos", "ativo", term=term, limit=limit)


def search_categoria(term: str = "", limit: int = 20) -> list[str]:
    return _search_distinct("gastos", "categoria", term=term, limit=limit)


def insert_expense_installments(
    first_date: date,
    description: str,
    category: str,
    total_amount: float | Decimal,
    num_installments: int,
) -> int:
    installments_build = installments.build_installments(
        total_amount, num_installments, first_date
    )
    clean_desc = description.strip()
    clean_cat = category.strip()

    sql = """
        INSERT INTO gastos (data, descricao, categoria, valor)
        VALUES (%s, %s, %s, %s)
    """
    params = [
        (
            due_date,
            f"{clean_desc} ({idx}/{total_n})" if total_n > 1 else clean_desc,
            clean_cat,
            amount,
        )
        for due_date, idx, total_n, amount in installments_build
    ]
    return _execute_many(sql, params)

def listar_anotacoes(
    vinculo_tipo: str | None = None,
    vinculo_valor: str | None = None,
    termo: str = "",
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []

    if vinculo_tipo and vinculo_tipo != "TODOS":
        clauses.append("vinculo_tipo = %s")
        params.append(vinculo_tipo)

    if vinculo_valor and vinculo_valor.strip():
        clauses.append("UPPER(vinculo_valor) = %s")
        params.append(vinculo_valor.strip().upper())

    if termo and termo.strip():
        like = f"%{termo.strip()}%"
        clauses.append("(titulo LIKE %s OR conteudo LIKE %s OR vinculo_valor LIKE %s)")
        params.extend([like, like, like])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"""
        SELECT
            id,
            vinculo_tipo,
            vinculo_valor,
            titulo,
            conteudo,
            fixada,
            criado_em,
            atualizado_em
        FROM anotacoes
        {where_sql}
        ORDER BY fixada DESC, atualizado_em DESC, id DESC
    """
    return _fetch_all_dict(query, tuple(params))


def inserir_anotacao(
    vinculo_tipo: str,
    vinculo_valor: str | None,
    titulo: str,
    conteudo: str,
    fixada: bool = False,
) -> None:
    tipo_limpo = vinculo_tipo.strip().upper()
    valor_limpo = None if tipo_limpo == "GERAL" or not vinculo_valor else vinculo_valor.strip().upper()
    query = """
        INSERT INTO anotacoes (vinculo_tipo, vinculo_valor, titulo, conteudo, fixada)
        VALUES (%s, %s, %s, %s, %s)
    """
    _execute_write(
        query,
        (tipo_limpo, valor_limpo, titulo.strip(), conteudo.strip(), 1 if fixada else 0),
    )


def alternar_fixar_anotacao(nota_id: int, fixada: bool) -> None:
    _execute_write(
        "UPDATE anotacoes SET fixada = %s WHERE id = %s",
        (1 if fixada else 0, int(nota_id)),
    )


def excluir_anotacao(nota_id: int) -> None:
    _execute_write("DELETE FROM anotacoes WHERE id = %s", (int(nota_id),))


def listar_ativos_e_categorias() -> tuple[list[str], list[str]]:
    ativos = sorted(
        {
            *(a.strip().upper() for a in search_assets("", limit=200)),
            *(a.strip().upper() for a in search_assets_investiment("", limit=200)),
        }
    )
    categorias = sorted({c.strip() for c in search_categoria("", limit=200)})
    return ativos, categorias