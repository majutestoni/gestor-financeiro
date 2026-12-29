from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import streamlit as st
from mysql.connector import Error as MySQLError

from gerenciador_financeiro import database

TYPE_OPTIONS: list[str] = ["S", "J", "D", "V", "O"]
TYPE_LABELS: dict[str, str] = {
    "S": "Salário",
    "J": "Juros sobre capital próprio",
    "D": "Dividendos",
    "V": "Venda",
    "O": "Outros",
}

PAGE_CSS = """
<style>
  .page-header-card {
    padding: 16px 20px;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.22);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.12), rgba(59, 130, 246, 0.06));
    margin-bottom: 14px;
  }
  .page-header-card h1 {
    margin: 0;
    font-size: 1.55rem;
    line-height: 1.25;
  }
  .page-header-card p {
    margin: 4px 0 0;
    font-size: 0.9rem;
    opacity: 0.8;
  }
  .preview-box {
    padding: 12px 14px;
    border-radius: 10px;
    border: 1px dashed rgba(128, 128, 128, 0.35);
    background: rgba(128, 128, 128, 0.05);
    font-variant-numeric: tabular-nums;
  }
</style>
"""


def _format_brl(value: Decimal) -> str:
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _parse_decimal(value: float | int | str | None) -> Decimal | None:
    if value is None:
        return None
    try:
        dec = Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    if not dec.is_finite() or dec <= Decimal("0"):
        return None
    return dec.quantize(Decimal("0.01"))


def _is_non_empty_str(value: str | None) -> bool:
    return bool(value and value.strip())


@st.cache_data(ttl=60)
def get_assets(query: str = "") -> list[str]:
    return database.search_assets(query, limit=100)


def _apply_reset_if_needed() -> None:
    if st.session_state.pop("reset_form", False):
        st.session_state["form_date"] = date.today()
        st.session_state["form_description"] = ""
        st.session_state["form_asset"] = None
        st.session_state["form_type"] = None
        st.session_state["form_value"] = None


def _render_header() -> None:
    st.markdown(PAGE_CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="page-header-card">
          <h1>➕ Registro de Entrada</h1>
          <p>Cadastre receitas, proventos e vendas com validação rápida e persistência no MySQL.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    try:
        st.set_page_config(page_title="Registro Entrada", page_icon="➕", layout="wide")
    except st.StreamlitAPIException:
        pass

    _render_header()
    _apply_reset_if_needed()

    if st.session_state.pop("flash_success", False):
        st.toast("Entrada registrada com sucesso!", icon="✅")
        st.success("Entrada salva no banco de dados.")

    with st.container(border=True):
        st.subheader("1. Identificação do ativo")
        assets = get_assets("")
        selected_asset = st.selectbox(
            "Ativo",
            options=assets,
            index=None,
            placeholder="Selecione um ativo existente ou digite um novo...",
            accept_new_options=True,
            key="form_asset",
            help="Apenas a sigla/código será salva em maiúsculo.",
        )
        asset = (selected_asset or "").strip().upper()

        st.divider()
        st.subheader("2. Detalhes da movimentação")

        with st.form("form_register", clear_on_submit=False):
            col_date, col_desc = st.columns([1.4, 2.6])
            with col_date:
                date_register = st.date_input("Data", key="form_date")
            with col_desc:
                description = st.text_input(
                    "Descrição",
                    placeholder="Ex.: Pagamento mensal, FII HGLG11, venda de cota...",
                    key="form_description",
                )

            col_type, col_amount = st.columns([2.2, 1.8])
            with col_type:
                type_code = st.pills(
                    "Tipo (código)",
                    options=TYPE_OPTIONS,
                    format_func=lambda code: f"{code} · {TYPE_LABELS[code]}",
                    key="form_type",
                )
            with col_amount:
                amount_raw = st.number_input(
                    "Valor (R$)",
                    value=None,
                    min_value=0.0,
                    step=0.01,
                    format="%.2f",
                    placeholder="0,00",
                    key="form_value",
                )

            amount_dec = _parse_decimal(amount_raw)
            preview_val = _format_brl(amount_dec) if amount_dec else "R$ 0,00"
            preview_type = TYPE_LABELS.get(type_code, "Não selecionado") if type_code else "Não selecionado"
            preview_asset = asset or "Não informado"

            st.markdown(
                f"""
                <div class="preview-box">
                  <strong>Prévia:</strong> {preview_asset} &nbsp;|&nbsp;
                  <strong>Tipo:</strong> {preview_type} ({type_code or "-"}) &nbsp;|&nbsp;
                  <strong>Valor:</strong> {preview_val}
                </div>
                """,
                unsafe_allow_html=True,
            )

            submitted = st.form_submit_button("Salvar entrada", type="primary", width="stretch")

    if not submitted:
        return

    errors: list[str] = []
    if not isinstance(date_register, date):
        errors.append("Informe uma data válida.")
    if not _is_non_empty_str(asset):
        errors.append("Selecione ou digite um ativo.")
    if type_code not in TYPE_OPTIONS:
        errors.append("Escolha um tipo válido (S, J, D, V ou O).")
    if amount_dec is None:
        errors.append("Informe um valor maior que R$ 0,00.")

    if errors:
        st.error(" • " + "\n • ".join(errors))
        return

    try:
        database.insert_income(
            date_register,
            description.strip(),
            asset,
            type_code,
            float(amount_dec),
        )
        get_assets.clear()
    except MySQLError as exc:
        st.error(f"Erro ao salvar no MySQL: {exc}")
    else:
        st.session_state["reset_form"] = True
        st.session_state["flash_success"] = True
        st.rerun()


main()