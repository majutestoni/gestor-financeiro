from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from gerenciador_financeiro import database
from mysql.connector import Error as MySQLError
import streamlit as st

ASSET_CLASSES: list[str] = [
    "Ações",
    "FII",
    "Renda Fixa",
    "Tesouro Direto",
    "ETF",
    "Poupança",
    "Cripto",
]

PAGE_CSS = """
<style>
  .invest-header {
    padding: 16px 20px;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.22);
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.14), rgba(16, 185, 129, 0.08));
    margin-bottom: 14px;
  }
  .invest-header h1 {
    margin: 0;
    font-size: 1.55rem;
    line-height: 1.25;
  }
  .invest-header p {
    margin: 4px 0 0;
    font-size: 0.9rem;
    opacity: 0.82;
  }
  .invest-preview {
    padding: 12px 14px;
    border-radius: 10px;
    border: 1px dashed rgba(128, 128, 128, 0.35);
    background: rgba(128, 128, 128, 0.05);
    font-variant-numeric: tabular-nums;
    margin-top: 8px;
  }
</style>
"""


def _format_brl(value: Decimal) -> str:
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _parse_positive_decimal(value: object) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        dec = Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    if not dec.is_finite() or dec <= Decimal("0"):
        return None
    return dec.quantize(Decimal("0.01"))


def _is_non_empty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


@st.cache_data(ttl=60)
def get_assets(query: str = "") -> list[str]:
    return database.search_assets_investiment(query, limit=100)


def _apply_reset_if_needed() -> None:
    if st.session_state.pop("reset_form", False):
        st.session_state["form_date"] = date.today()
        st.session_state["form_asset"] = None
        st.session_state["form_class"] = None
        st.session_state["form_value"] = None
        st.session_state["form_quantity"] = None


def _render_header() -> None:
    st.markdown(PAGE_CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="invest-header">
          <h1>💲 Registro de Investimentos</h1>
          <p>Registre aportes e compras de ativos com cálculo decimal em tempo real.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    try:
        st.set_page_config(
            page_title="Registro Investimento",
            page_icon="💲",
            layout="wide",
        )
    except st.StreamlitAPIException:
        pass

    _render_header()
    _apply_reset_if_needed()

    if st.session_state.pop("flash_success", False):
        st.toast("Investimento registrado com sucesso!", icon="✅")
        st.success("Investimento salvo no banco de dados.")

    with st.container(border=True):
        st.subheader("1. Ativo e classe")
        col_asset, col_class = st.columns([2.2, 1.8])
        with col_asset:
            assets = get_assets("")
            selected_asset = st.selectbox(
                "Ativo",
                options=assets,
                index=None,
                placeholder="Selecione ou digite um ticker (ex.: HGLG11)...",
                accept_new_options=True,
                key="form_asset",
            )
        with col_class:
            selected_class = st.selectbox(
                "Classe",
                options=ASSET_CLASSES,
                index=None,
                placeholder="Ex.: Ações, FII, Renda Fixa...",
                accept_new_options=True,
                key="form_class",
            )

        asset = (selected_asset or "").strip().upper()
        class_investiment = (selected_class or "").strip()

        st.divider()
        st.subheader("2. Data, preço e quantidade")

        col_date, col_val, col_qty, col_total = st.columns(
            [1.6, 1.8, 1.3, 1.8], vertical_alignment="bottom"
        )
        with col_date:
            date_register = st.date_input("Data", key="form_date")
        with col_val:
            amount_unit_raw = st.number_input(
                "Valor unitário (R$)",
                value=None,
                min_value=0.0,
                step=0.01,
                format="%.2f",
                placeholder="0,00",
                key="form_value",
            )
        with col_qty:
            quantity_raw = st.number_input(
                "Quantidade",
                value=None,
                min_value=0,
                step=1,
                placeholder="0",
                key="form_quantity",
            )

        unit_dec = _parse_positive_decimal(amount_unit_raw) or Decimal("0.00")
        qty_int = max(0, int(quantity_raw or 0))
        total_decimal = (unit_dec * Decimal(qty_int)).quantize(Decimal("0.01"))

        with col_total:
            st.metric("Total da operação", _format_brl(total_decimal))

        st.markdown(
            f"""
            <div class="invest-preview">
              <strong>Prévia:</strong> {asset or "Não informado"} &nbsp;|&nbsp;
              <strong>Classe:</strong> {class_investiment or "Não informada"} &nbsp;|&nbsp;
              <strong>Qtd:</strong> {qty_int} &nbsp;|&nbsp;
              <strong>Unitário:</strong> {_format_brl(unit_dec)} &nbsp;|&nbsp;
              <strong>Total:</strong> {_format_brl(total_decimal)}
            </div>
            """,
            unsafe_allow_html=True,
        )

        send = st.button("Salvar investimento", type="primary", width="stretch")

    if not send:
        return

    errors: list[str] = []
    if not isinstance(date_register, date):
        errors.append("Informe uma data válida.")
    if not _is_non_empty_str(asset):
        errors.append("Selecione ou digite um ativo.")
    if not _is_non_empty_str(class_investiment):
        errors.append("Selecione ou digite uma classe.")
    if unit_dec <= Decimal("0.00"):
        errors.append("Informe um valor unitário maior que R$ 0,00.")
    if qty_int <= 0:
        errors.append("Informe uma quantidade maior que 0.")

    if errors:
        st.error(" • " + "\n • ".join(errors))
        return

    try:
        database.insert_investiment(
            date_register,
            asset,
            class_investiment,
            float(unit_dec),
            qty_int,
            float(total_decimal),
        )
        get_assets.clear()
    except MySQLError as exc:
        st.error(f"Erro ao salvar no MySQL: {exc}")
    else:
        st.session_state["reset_form"] = True
        st.session_state["flash_success"] = True
        st.rerun()


main()