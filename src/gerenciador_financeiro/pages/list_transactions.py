from __future__ import annotations

from decimal import Decimal, InvalidOperation
import pandas as pd
import streamlit as st

from gerenciador_financeiro import database

PAGE_CSS = """
<style>
  .tx-header {
    padding: 16px 20px;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.22);
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.14), rgba(14, 165, 233, 0.08));
    margin-bottom: 14px;
  }
  .tx-header h1 {
    margin: 0;
    font-size: 1.55rem;
    line-height: 1.25;
  }
  .tx-header p {
    margin: 4px 0 0;
    font-size: 0.9rem;
    opacity: 0.82;
  }
</style>
"""


def _to_decimal(valor: object) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return Decimal("0.00")
    try:
        dec = Decimal(str(valor).replace(",", "."))
        return dec if dec.is_finite() else Decimal("0.00")
    except (InvalidOperation, ValueError):
        return Decimal("0.00")


def formatar_brl(valor: Decimal | float | int) -> str:
    dec = _to_decimal(valor).quantize(Decimal("0.01"))
    sinal = "-" if dec < 0 else ""
    texto = f"{abs(dec):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {texto}"


@st.cache_data(ttl=30)
def _load_all_transactions() -> tuple[list, list, list]:
    return (
        database.listar_receitas(),
        database.listar_gastos(),
        database.listar_investimentos(),
    )


def _apply_common_filters(
    df: pd.DataFrame,
    filter_col: str | None,
    filter_label: str,
    key_prefix: str,
    search_cols: list[str],
) -> pd.DataFrame:
    c_filter, c_search, c_period = st.columns([1.5, 2.2, 1.3], vertical_alignment="bottom")

    filtered = df.copy()

    if filter_col and filter_col in filtered.columns:
        opcoes = ["Todas"] + sorted(
            filtered[filter_col].dropna().astype(str).unique().tolist()
        )
        with c_filter:
            escolhido = st.selectbox(filter_label, options=opcoes, key=f"{key_prefix}_sel")
        if escolhido != "Todas":
            filtered = filtered[filtered[filter_col].astype(str) == escolhido]
    else:
        with c_filter:
            st.empty()

    with c_search:
        termo = st.text_input(
            "Buscar",
            placeholder="Digite para filtrar...",
            key=f"{key_prefix}_search",
        ).strip().lower()

    if termo:
        mask = pd.Series(False, index=filtered.index)
        for col in search_cols:
            if col in filtered.columns:
                mask = mask | filtered[col].astype(str).str.lower().str.contains(termo, regex=False)
        filtered = filtered[mask]

    if "Data" in filtered.columns:
        datas = pd.to_datetime(filtered["Data"], errors="coerce")
        meses = ["Todos"] + sorted(datas.dropna().dt.strftime("%Y-%m").unique().tolist(), reverse=True)
        with c_period:
            mes_sel = st.selectbox("Mês", options=meses, key=f"{key_prefix}_month")
        if mes_sel != "Todos":
            filtered = filtered[datas.dt.strftime("%Y-%m") == mes_sel]

    return filtered


def _render_table_section(
    df: pd.DataFrame,
    empty_msg: str,
    filter_col: str | None,
    filter_label: str,
    key_prefix: str,
    search_cols: list[str],
    value_col: str = "Valor (R$)",
    csv_name: str = "transacoes.csv",
) -> None:
    if df.empty:
        st.info(empty_msg)
        return

    df_view = _apply_common_filters(df, filter_col, filter_label, key_prefix, search_cols)

    if df_view.empty:
        st.warning("Nenhum registro corresponde aos filtros atuais.")
        return

    subtotal = sum((_to_decimal(v) for v in df_view[value_col]), Decimal("0.00")) if value_col in df_view.columns else Decimal("0.00")

    m1, m2, _ = st.columns([1.5, 1.5, 3])
    m1.metric("Registros exibidos", len(df_view))
    m2.metric("Subtotal filtrado", formatar_brl(subtotal))

    col_cfg = {}
    for col in ("Valor (R$)", "Valor unitário"):
        if col in df_view.columns:
            col_cfg[col] = st.column_config.NumberColumn(col, format="R$ %.2f")

    st.dataframe(
        df_view,
        width="stretch",
        hide_index=True,
        column_config=col_cfg,
    )

    st.download_button(
        "Exportar CSV",
        data=df_view.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name=csv_name,
        mime="text/csv",
        key=f"dl_{key_prefix}",
    )


def main() -> None:
    try:
        st.set_page_config(
            page_title="Lista de transações",
            page_icon="👾",
            layout="wide",
        )
    except st.StreamlitAPIException:
        pass

    st.markdown(PAGE_CSS, unsafe_allow_html=True)

    col_title, col_btn = st.columns([5, 1], vertical_alignment="center")
    with col_title:
        st.markdown(
            """
            <div class="tx-header">
              <h1>👾 Lista de transações</h1>
              <p>Consulte, filtre e exporte receitas, gastos e investimentos.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_btn:
        if st.button("Atualizar", width="stretch"):
            _load_all_transactions.clear()
            st.rerun()

    try:
        receitas, gastos, investimentos = _load_all_transactions()
    except Exception as exc:
        st.error(f"Erro ao carregar movimentações do MySQL: {exc}")
        return

    total_receitas = sum((_to_decimal(r.valor) for r in receitas), Decimal("0.00"))
    total_gastos = sum((_to_decimal(g.valor) for g in gastos), Decimal("0.00"))
    total_investimentos = sum((_to_decimal(i.valor_total) for i in investimentos), Decimal("0.00"))
    saldo_liquido = total_receitas - total_gastos - total_investimentos

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Receitas", formatar_brl(total_receitas))
    c2.metric("Gastos", formatar_brl(total_gastos))
    c3.metric("Investimentos", formatar_brl(total_investimentos))
    c4.metric(
        "Saldo líquido",
        formatar_brl(saldo_liquido),
        delta=formatar_brl(saldo_liquido),
        delta_color="normal" if saldo_liquido >= 0 else "inverse",
    )

    st.divider()

    df_gastos = pd.DataFrame(
        [
            {
                "ID": l.id,
                "Data": l.data,
                "Descrição": l.descricao,
                "Categoria": l.categoria,
                "Valor (R$)": float(_to_decimal(l.valor)),
            }
            for l in gastos
        ]
    ) if gastos else pd.DataFrame()

    df_receitas = pd.DataFrame(
        [
            {
                "ID": l.id,
                "Data": l.data,
                "Descrição": l.descricao,
                "Ativo": l.ativo,
                "Tipo": l.tipo,
                "Valor (R$)": float(_to_decimal(l.valor)),
            }
            for l in receitas
        ]
    ) if receitas else pd.DataFrame()

    df_investimentos = pd.DataFrame(
        [
            {
                "ID": l.id,
                "Data": l.data,
                "Ativo": l.ativo,
                "Classe": l.classe,
                "Quantidade": l.quantidade,
                "Valor unitário": float(_to_decimal(l.valor_unitario)),
                "Valor (R$)": float(_to_decimal(l.valor_total)),
            }
            for l in investimentos
        ]
    ) if investimentos else pd.DataFrame()

    # Consolidado unificado para visão geral rápida
    frames_unificados = []
    if not df_receitas.empty:
        tmp = df_receitas[["ID", "Data", "Descrição", "Ativo", "Valor (R$)"]].copy()
        tmp.insert(1, "Origem", "Receita")
        tmp["Item"] = tmp["Ativo"]
        frames_unificados.append(tmp[["ID", "Origem", "Data", "Item", "Descrição", "Valor (R$)"]])
    if not df_gastos.empty:
        tmp = df_gastos[["ID", "Data", "Descrição", "Categoria", "Valor (R$)"]].copy()
        tmp.insert(1, "Origem", "Gasto")
        tmp["Item"] = tmp["Categoria"]
        frames_unificados.append(tmp[["ID", "Origem", "Data", "Item", "Descrição", "Valor (R$)"]])
    if not df_investimentos.empty:
        tmp = df_investimentos[["ID", "Data", "Ativo", "Classe", "Valor (R$)"]].copy()
        tmp.insert(1, "Origem", "Investimento")
        tmp["Descrição"] = tmp["Classe"]
        tmp["Item"] = tmp["Ativo"]
        frames_unificados.append(tmp[["ID", "Origem", "Data", "Item", "Descrição", "Valor (R$)"]])

    df_todas = (
        pd.concat(frames_unificados, ignore_index=True).sort_values("Data", ascending=False)
        if frames_unificados
        else pd.DataFrame()
    )

    tab_all, tab_exp, tab_inc, tab_inv = st.tabs(
        [
            f"Todas ({len(df_todas)})",
            f"Gastos ({len(df_gastos)})",
            f"Receitas ({len(df_receitas)})",
            f"Investimentos ({len(df_investimentos)})",
        ]
    )

    with tab_all:
        _render_table_section(
            df_todas,
            empty_msg="Nenhuma movimentação encontrada.",
            filter_col="Origem",
            filter_label="Filtrar por origem",
            key_prefix="all",
            search_cols=["Item", "Descrição"],
            csv_name="todas_transacoes.csv",
        )

    with tab_exp:
        _render_table_section(
            df_gastos,
            empty_msg="Nenhum gasto encontrado na tabela 'gastos'.",
            filter_col="Categoria",
            filter_label="Filtrar por categoria",
            key_prefix="exp",
            search_cols=["Descrição", "Categoria"],
            csv_name="gastos.csv",
        )

    with tab_inc:
        _render_table_section(
            df_receitas,
            empty_msg="Nenhuma receita encontrada na tabela 'receitas'.",
            filter_col="Ativo",
            filter_label="Filtrar por ativo",
            key_prefix="inc",
            search_cols=["Descrição", "Ativo", "Tipo"],
            csv_name="receitas.csv",
        )

    with tab_inv:
        _render_table_section(
            df_investimentos,
            empty_msg="Nenhum investimento encontrado na tabela 'investimentos'.",
            filter_col="Classe",
            filter_label="Filtrar por classe",
            key_prefix="inv",
            search_cols=["Ativo", "Classe"],
            csv_name="investimentos.csv",
        )


main()