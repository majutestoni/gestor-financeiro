import os
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from datetime import date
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
        collation="utf8mb4_general_ci"
    )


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

    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(sql_receitas)
            cursor.execute(sql_gastos)
            cursor.execute(sql_investimentos)
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        print(f"Erro ao criar tabelas: {e}")
    finally:
        if conn and conn.is_connected():
            conn.close()


def listar_receitas() -> list[Receita]:
    query = "SELECT id, data, descricao, ativo, tipo, valor FROM receitas ORDER BY data DESC, id DESC"
    conn = None
    try:
        conn = get_connection()
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(query)
            return [Receita.from_row(row) for row in cursor.fetchall()]
    except Error as e:
        raise RuntimeError(f"Erro ao listar receitas: {e}") from e
    finally:
        if conn and conn.is_connected():
            conn.close()


def listar_gastos() -> list[Gasto]:
    query = "SELECT id, data, descricao, categoria, valor FROM gastos ORDER BY data DESC, id DESC"
    conn = None
    try:
        conn = get_connection()
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(query)
            return [Gasto.from_row(row) for row in cursor.fetchall()]
    except Error as e:
        raise RuntimeError(f"Erro ao listar gastos: {e}") from e
    finally:
        if conn and conn.is_connected():
            conn.close()


def listar_investimentos() -> list[Investimento]:
    query = """
    SELECT id, data, ativo, classe, valor_unitario, quantidade, valor_total
    FROM investimentos
    ORDER BY data DESC, id DESC
    """
    conn = None
    try:
        conn = get_connection()
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(query)
            return [Investimento.from_row(row) for row in cursor.fetchall()]
    except Error as e:
        raise RuntimeError(f"Erro ao listar investimentos: {e}") from e
    finally:
        if conn and conn.is_connected():
            conn.close()

def insert_income(date_register: date, description: str, asset: str,
                  type_register: str, amount: float) -> Receita:
    con = get_connection()
    try:
        with con.cursor() as cursor:
            cursor.execute("""
                           INSERT INTO receitas (data, descricao, ativo, tipo, valor)
                           VALUES (%s, %s, %s, %s, %s)
                           """, 
                           (
                               date_register, description.strip(), asset.strip().upper(),
                               type_register.strip().upper(), float(amount)
                           ))
        con.commit()
    except Error:
        con.rollback()
        raise
    finally:
        con.close()

def insert_expense(date_register: date, description: str, category: str, amount: float) -> Gasto:
    con = get_connection()
    try:
        with con.cursor() as cursor:
            cursor.execute("""
                              INSERT INTO gastos (data, descricao, categoria, valor)
                                                      VALUES (%s, %s, %s, %s)
                           """,
                           (
                               date_register, description, category, float(amount)
                           )
                           )
            con.commit()
    except Error:
        con.rollback()
        raise
    finally:
        con.close()
        
def insert_investiment(date_register: date, asset: str, class_investment: str,
                       amount_unity: float, quantity: int, amount: float) -> Investimento:
    con = get_connection()
    try:
        with con.cursor() as cursor:
            cursor.execute("""
                            INSERT INTO investimentos (data, ativo, classe, valor_unitario, quantidade, valor_total)
                                VALUES (%s, %s, %s, %s,  %s,  %s)
                           """,
                           (
                               date_register, asset, class_investment, float(amount_unity),
                               int(quantity), float(amount)
                           ))
            con.commit()
    except Error:
        con.rollback()
        raise
    finally:
        con.close()

def search_assets(term: str = "", limit: int = 20) -> list[str]:
    con = get_connection()
    try:
        with con.cursor(buffered=True) as cursor:
            cleaned = term.strip().upper()
            safe_limit = max(1, int(limit))

            if cleaned:
                cursor.execute(
                    """
                    SELECT DISTINCT ativo
                    FROM receitas
                    WHERE UPPER(ativo) LIKE %s
                    ORDER BY ativo
                    LIMIT %s
                    """,
                    (f"%{cleaned}%", safe_limit),
                )
            else:
                cursor.execute(
                    """
                    SELECT DISTINCT ativo
                    FROM receitas
                    ORDER BY ativo
                    LIMIT %s
                    """,
                    (safe_limit,),
                )

            if not cursor.with_rows:
                return []

            rows = cursor.fetchall()
            return [row[0] for row in rows if row and row[0]]
    finally:
        con.close()
        
def search_assets_investiment(term: str = "", limit: int = 20) -> list[str]:
    con = get_connection()
    try:
        with con.cursor(buffered=True) as cursor:
            cleaned = term.strip().upper()
            safe_limit = max(1, int(limit))

            if cleaned:
                cursor.execute(
                    """
                    SELECT DISTINCT ativo
                    FROM investimentos
                    WHERE UPPER(ativo) LIKE %s
                    ORDER BY ativo
                    LIMIT %s
                    """,
                    (f"%{cleaned}%", safe_limit),
                )
            else:
                cursor.execute(
                    """
                    SELECT DISTINCT ativo
                    FROM investimentos
                    ORDER BY ativo
                    LIMIT %s
                    """,
                    (safe_limit,),
                )

            if not cursor.with_rows:
                return []

            rows = cursor.fetchall()
            return [row[0] for row in rows if row and row[0]]
    finally:
        con.close()
           
def search_categoria(term: str = '', limit: int = 20) -> list[str]:
    con = get_connection()
    try:
        with con.cursor(buffered=True) as cursor:
            cleaned = term.strip()
            safe_limit = max(1, int(limit))
            if cleaned:
                cursor.execute(
                    """
                    SELECT DISTINCT categoria
                    FROM gastos
                    WHERE categoria LIKE %s
                    ORDER BY categoria
                    LIMIT %s
                    """,
                    (f"%{cleaned}%", safe_limit),
                )
            else:
                cursor.execute(
                    """
                    SELECT DISTINCT categoria
                    FROM gastos
                    ORDER BY categoria
                    LIMIT %s
                    """,
                    (safe_limit,),
                )
            
            if not cursor.with_rows:
                return []
            
            rows = cursor.fetchall()
            return [row[0] for row in rows if row and row[0]]
    finally:
        con.close()
        

def insert_expense_installments(
    first_date: date,
    description: str,
    category: str,
    total_amount: float,
    num_installments: int,
) -> int:
    installments_build = installments.build_installments(total_amount, num_installments, first_date)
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

    con = get_connection()
    try:
        with con.cursor() as cursor:
            cursor.executemany(sql, params)
        con.commit()
        return len(params)
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()