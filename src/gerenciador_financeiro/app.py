from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import html
import pandas as pd
import streamlit as st

from gerenciador_financeiro import database

YEARS_OPTIONS = [2027, 2026, 2025]

MONTH_COLS = [
    (1, "Jan"),
    (2, "Fev"),
    (3, "Mar"),
    (4, "Abr"),
    (5, "Mai"),
    (6, "Jun"),
    (7, "Jul"),
    (8, "Ago"),
    (9, "Set"),
    (10, "Out"),
    (11, "Nov"),
    (12, "Dez"),
]

APP_CSS = """
<style>
  .hero-banner {
    padding: 18px 22px;
    border-radius: 14px;
    border: 1px solid rgba(128, 128, 128, 0.22);
    background: linear-gradient(120deg, rgba(16, 185, 129, 0.12), rgba(59, 130, 246, 0.08));
    margin-bottom: 16px;
  }
  .hero-banner h1 {
    margin: 0;
    font-size: 1.7rem;
    letter-spacing: -0.02em;
  }
  .hero-banner p {
    margin: 4px 0 0;
    opacity: 0.82;
    font-size: 0.94rem;
  }
  .pivot-wrap {
    width: 100%;
    overflow-x: auto;
    border: 1px solid rgba(128, 128, 128, 0.28);
    border-radius: 12px;
    background: var(--background-color, #ffffff);
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
  }
  table.pivot-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
    line-height: 1.38;
    font-variant-numeric: tabular-nums;
  }
  table.pivot-table thead th {
    position: sticky;
    top: 0;
    z-index: 2;
    background: #18202c;
    color: #f8fafc;
    font-weight: 600;
    padding: 10px 8px;
    border-bottom: 2px solid #0f172a;
    white-space: nowrap;
  }
  table.pivot-table thead th:first-child {
    text-align: left;
    padding-left: 14px;
    left: 0;
    z-index: 3;
  }
  table.pivot-table tbody td {
    padding: 7px 8px;
    border-bottom: 1px solid rgba(128, 128, 128, 0.15);
    white-space: nowrap;
  }
  table.pivot-table tbody tr:nth-child(even):not(.total-row) {
    background: rgba(128, 128, 128, 0.05);
  }
  table.pivot-table tbody tr:hover:not(.total-row) {
    background: rgba(59, 130, 246, 0.11);
  }
  table.pivot-table td.cat {
    text-align: left;
    font-weight: 600;
    padding-left: 14px;
    position: sticky;
    left: 0;
    z-index: 1;
    background: #ffffff;
    border-right: 1px solid rgba(128, 128, 128, 0.16);
  }
  table.pivot-table tbody tr:nth-child(even):not(.total-row) td.cat {
    background: #f5f7fa;
  }
  table.pivot-table th.num,
  table.pivot-table td.num {
    text-align: right;
  }
  table.pivot-table td.zero {
    color: rgba(128, 128, 128, 0.6);
  }
  table.pivot-table td.total-col {
    font-weight: 700;
    background: rgba(128, 128, 128, 0.09);
  }
  table.pivot-table tr.total-row td {
    background: #e5e7eb;
    color: #111827;
    font-weight: 700;
    border-top: 2px solid #374151;
    padding: 10px 8px;
  }
  table.pivot-table tr.total-row td.cat {
    background: #dce0e6;
  }
  @media (prefers-color-scheme: dark) {
    .pivot-wrap { background: #0e1117; }
    table.pivot-table td.cat { background: #0e1117; }
    table.pivot-table tbody tr:nth-child(even):not(.total-row) td.cat {
      background: #151922;
    }
    table.pivot-table tr.total-row td {
      background: #232936;
      color: #f8fafc;
      border-top-color: #94a3b8;
    }
    table.pivot-table tr.total-row td.cat {
      background: #2c3344;
    }
  }
</style>
"""


def _to_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return Decimal("0.00")
    try:
        dec = Decimal(str(value).replace(",", "."))
        return dec if dec.is_finite() else Decimal("0.00")
    except (InvalidOperation, ValueError):
        return Decimal("0.00")


def _fmt_brl(value: Decimal | float, dash_if_zero: bool = False) -> str:
    dec = _to_decimal(value).quantize(Decimal("0.01"))
    if dash_if_zero and dec == Decimal("0.00"):
        return "R$ -"
    sign = "-" if dec < 0 else ""
    abs_val = abs(dec)
    formatted = f"{abs_val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}R$ {formatted}"


def _build_pivot_table(
    registros: list,
    index_col: str = "categoria",
    hide_empty: bool = True,
    search_term: str = "",
) -> pd.DataFrame:
    if not registros:
        return pd.DataFrame()

    df = pd.DataFrame(registros)
    if df.empty or "total" not in df.columns:
        return pd.DataFrame()

    df["total_dec"] = df["total"].apply(_to_decimal)
    df["total_num"] = df["total_dec"].astype(float)

    if index_col not in df.columns:
        df[index_col] = "Sem identificação"
    else:
        df[index_col] = df[index_col].fillna("Sem identificação").astype(str).str.strip()
        df.loc[df[index_col] == "", index_col] = "Sem identificação"

    if "mes_num" not in df.columns and "mes" in df.columns:
        parsed = pd.to_datetime(df["mes"].astype(str) + "-01", errors="coerce")
        df["mes_num"] = parsed.dt.month

    df = df.dropna(subset=["mes_num"])
    if df.empty:
        return pd.DataFrame()

    pivot = df.pivot_table(
        index=index_col,
        columns="mes_num",
        values="total_num",
        aggfunc="sum",
        fill_value=0.0,
    )

    for month_num, _ in MONTH_COLS:
        if month_num not in pivot.columns:
            pivot[month_num] = 0.0

    pivot = pivot[[m for m, _ in MONTH_COLS]]
    pivot.columns = [label for _, label in MONTH_COLS]

    pivot["TOTAL"] = pivot.sum(axis=1)

    if hide_empty:
        pivot = pivot[pivot["TOTAL"] > 0]

    term = search_term.strip().lower()
    if term:
        mask = pivot.index.to_series().str.lower().str.contains(term, regex=False)
        pivot = pivot[mask]

    return pivot.sort_values("TOTAL", ascending=False)


def render_pivot_table_html(
    tabela: pd.DataFrame,
    index_label: str = "Categoria",
) -> str:
    month_names = [label for _, label in MONTH_COLS]
    cols = month_names + ["TOTAL"]

    headers_html = "".join(f'<th class="num">{html.escape(c)}</th>' for c in cols)

    body_rows = []
    for item, row in tabela.iterrows():
        is_total = item == "Total"
        row_cls = ' class="total-row"' if is_total else ""
        cells = [f'<td class="cat">{html.escape(str(item))}</td>']

        for m in month_names:
            val = _to_decimal(row[m])
            txt = _fmt_brl(val, dash_if_zero=not is_total)
            zero_cls = " zero" if (not is_total and val == Decimal("0.00")) else ""
            cells.append(f'<td class="num{zero_cls}">{txt}</td>')

        total_val = _to_decimal(row["TOTAL"])
        cells.append(
            f'<td class="num total-col">{_fmt_brl(total_val, dash_if_zero=False)}</td>'
        )
        body_rows.append(f"<tr{row_cls}>{''.join(cells)}</tr>")

    return f"""
    <div class="pivot-wrap">
      <table class="pivot-table">
        <thead>
          <tr>
            <th>{html.escape(index_label)}</th>
            {headers_html}
          </tr>
        </thead>
        <tbody>
          {''.join(body_rows)}
        </tbody>
      </table>
    </div>
    """


def _sum_column_decimal(pivot: pd.DataFrame, col: str = "TOTAL") -> Decimal:
    if pivot.empty or col not in pivot.columns:
        return Decimal("0.00")
    return sum((_to_decimal(v) for v in pivot[col]), Decimal("0.00"))


def _render_section(
    pivot: pd.DataFrame,
    label: str,
    item_label: str,
    file_prefix: str,
    selected_year: int,
) -> None:
    if pivot.empty:
        st.info(f"Nenhum registro de {label.lower()} encontrado para {selected_year}.")
        return

    total_ano = _sum_column_decimal(pivot, "TOTAL")
    media_mensal = (total_ano / Decimal("12")).quantize(Decimal("0.01"))
    top_item = str(pivot["TOTAL"].idxmax())
    top_val = _to_decimal(pivot["TOTAL"].max())

    k1, k2, k3 = st.columns(3)
    k1.metric(f"Total de {label.lower()} no ano", _fmt_brl(total_ano))
    k2.metric("Média mensal", _fmt_brl(media_mensal))
    k3.metric(f"Maior {item_label.lower()}", f"{top_item} ({_fmt_brl(top_val)})")

    total_row = pivot.sum(axis=0)
    total_row.name = "Total"
    tabela = pd.concat([pivot, total_row.to_frame().T])

    st.markdown(
        render_pivot_table_html(tabela, index_label=item_label),
        unsafe_allow_html=True,
    )

    col_dl, _ = st.columns([1.4, 4.6])
    with col_dl:
        st.download_button(
            f"Baixar CSV ({label})",
            data=tabela.to_csv(sep=";", decimal=",").encode("utf-8-sig"),
            file_name=f"{file_prefix}_{selected_year}.csv",
            mime="text/csv",
            key=f"download_{file_prefix}_{selected_year}",
            width="stretch",
        )


st.set_page_config(
    page_title="Gestor financeiro",
    page_icon="💰",
    layout="wide",
)
st.markdown(APP_CSS, unsafe_allow_html=True)


def overview_page() -> None:
    try:
        database.criar_tabelas()
    except Exception as exc:
        st.error(f"Falha ao inicializar tabelas no banco: {exc}")
        return

    st.markdown(
        """
        <div class="hero-banner">
          <h1>💰 Gestor financeiro</h1>
          <p>Consolidado anual de receitas, gastos e investimentos com leitura mensal.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    default_year = date.today().year if date.today().year in YEARS_OPTIONS else YEARS_OPTIONS[1]

    with st.container(border=True):
        c_year, c_search, c_hide = st.columns([1.2, 2.6, 1.4], vertical_alignment="bottom")
        with c_year:
            selected_year = st.selectbox(
                "Ano de referência",
                options=YEARS_OPTIONS,
                index=YEARS_OPTIONS.index(default_year),
            )
        with c_search:
            search_term = st.text_input(
                "Filtrar ativo / categoria",
                placeholder="Ex.: HGLG11, Mercado, Salário...",
            )
        with c_hide:
            hide_empty = st.checkbox("Ocultar zerados", value=True)

    try:
        receitas_mes = database.listar_receitas_mes(selected_year)
        gastos_mes = database.listar_gastos_mes(selected_year)
        investimentos_mes = database.listar_investimentos_mes(selected_year)
    except Exception as exc:
        st.error(f"Erro ao carregar dados do ano {selected_year}: {exc}")
        return

    pivot_receitas = _build_pivot_table(
        receitas_mes,
        index_col="ativo",
        hide_empty=hide_empty,
        search_term=search_term,
    )
    pivot_gastos = _build_pivot_table(
        gastos_mes,
        index_col="categoria",
        hide_empty=hide_empty,
        search_term=search_term,
    )
    pivot_investimentos = _build_pivot_table(
        investimentos_mes,
        index_col="ativo",
        hide_empty=hide_empty,
        search_term=search_term,
    )

    total_receitas = _sum_column_decimal(pivot_receitas, "TOTAL")
    total_gastos = _sum_column_decimal(pivot_gastos, "TOTAL")
    total_investimentos = _sum_column_decimal(pivot_investimentos, "TOTAL")
    saldo_ano = total_receitas - total_gastos - total_investimentos

    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Receitas no ano", _fmt_brl(total_receitas))
    s2.metric("Gastos no ano", _fmt_brl(total_gastos))
    s3.metric("Investimentos no ano", _fmt_brl(total_investimentos))
    s4.metric(
        "Saldo líquido do ano",
        _fmt_brl(saldo_ano),
        delta=_fmt_brl(saldo_ano),
        delta_color="normal" if saldo_ano >= 0 else "inverse",
    )

    st.divider()

    tab_receitas, tab_gastos, tab_investimentos = st.tabs(
        [
            f"📈 Receitas ({len(pivot_receitas)})",
            f"📉 Gastos ({len(pivot_gastos)})",
            f"💎 Investimentos ({len(pivot_investimentos)})",
        ]
    )

    with tab_receitas:
        _render_section(pivot_receitas, "Receitas", "Ativo", "receitas", selected_year)

    with tab_gastos:
        _render_section(pivot_gastos, "Gastos", "Categoria", "gastos", selected_year)

    with tab_investimentos:
        _render_section(
            pivot_investimentos,
            "Investimentos",
            "Ativo",
            "investimentos",
            selected_year,
        )


nav = st.navigation(
    {
        "Painel": [
            st.Page(overview_page, title="Visão geral", icon=":material/dashboard:", default=True),
            st.Page("pages/list_transactions.py", title="Lista de transações", icon=":material/receipt_long:"),
            st.Page("pages/notes.py", title="Anotações", icon=":material/edit_note:"),
        ],
        "Lançamentos": [
            st.Page("pages/register_income.py", title="Registro Entrada", icon=":material/add_circle:"),
            st.Page("pages/register_expense.py", title="Registro Gasto", icon=":material/remove_circle:"),
            st.Page("pages/register_investiment.py", title="Registro Investimento", icon=":material/savings:"),
        ],
    }
)
nav.run()