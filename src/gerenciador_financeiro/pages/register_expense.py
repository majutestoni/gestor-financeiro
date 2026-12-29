from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_DOWN
import streamlit as st
from mysql.connector import Error as MySQLError

from gerenciador_financeiro import database

PAGE_CSS = """
<style>
  .expense-header {
    padding: 16px 20px;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.22);
    background: linear-gradient(135deg, rgba(239, 68, 68, 0.12), rgba(245, 158, 11, 0.06));
    margin-bottom: 14px;
  }
  .expense-header h1 {
    margin: 0;
    font-size: 1.55rem;
    line-height: 1.25;
  }
  .expense-header p {
    margin: 4px 0 0;
    font-size: 0.9rem;
    opacity: 0.82;
  }
  .expense-preview {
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


def _add_months(base_date: date, months: int) -> date:
    year = base_date.year + (base_date.month - 1 + months) // 12
    month = (base_date.month - 1 + months) % 12 + 1
    is_leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days_in_month = [31, 29 if is_leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return date(year, month, min(base_date.day, days_in_month[month - 1]))


@st.cache_data(ttl=60)
def get_categories(term: str = "") -> list[str]:
    return database.search_categoria(term, limit=100)


def _apply_reset_if_needed() -> None:
    if st.session_state.pop("reset_form", False):
        st.session_state["form_date"] = date.today()
        st.session_state["form_description"] = ""
        st.session_state["form_type"] = None
        st.session_state["form_value"] = None
        st.session_state["form_installments"] = 1


def _render_header() -> None:
    st.markdown(PAGE_CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="expense-header">
          <h1>➖ Registro de Gasto</h1>
          <p>Lance compras à vista ou parceladas com divisão decimal exata no MySQL.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    try:
        st.set_page_config(
            page_title="Registro Gasto",
            page_icon="➖",
            layout="wide",
        )
    except st.StreamlitAPIException:
        pass

    _render_header()
    _apply_reset_if_needed()

    if st.session_state.pop("flash_success", False):
        count = st.session_state.pop("flash_inserted_count", 1)
        msg = (
            f"Gasto parcelado registrado ({count} parcelas)."
            if count > 1
            else "Gasto registrado com sucesso."
        )
        st.toast(msg, icon="✅")
        st.success(msg)

    with st.container(border=True):
        st.subheader("1. Categoria")
        categories = get_categories("")
        selected_category = st.selectbox(
            "Categoria",
            options=categories,
            index=None,
            placeholder="Selecione uma categoria ou digite uma nova...",
            accept_new_options=True,
            key="form_type",
        )
        category = (selected_category or "").strip()

        st.divider()
        st.subheader("2. Valor e parcelamento")

        col_date, col_des = st.columns([1.4, 2.6])
        with col_date:
            date_register = st.date_input("Data da 1ª parcela", key="form_date")
        with col_des:
            description = st.text_input(
                "Descrição",
                placeholder="Ex.: Mercado, Notebook, Farmácia...",
                key="form_description",
            )

        col_amo, col_ins, col_val_ins = st.columns([2.0, 1.2, 1.8], vertical_alignment="bottom")
        with col_amo:
            total_amount_raw = st.number_input(
                "Valor total (R$)",
                value=None,
                min_value=0.0,
                step=0.01,
                format="%.2f",
                placeholder="0,00",
                key="form_value",
            )
        with col_ins:
            installments_raw = st.number_input(
                "Parcelas",
                value=1,
                min_value=1,
                max_value=120,
                step=1,
                key="form_installments",
            )

        installments = max(1, int(installments_raw or 1))
        total_dec = _parse_positive_decimal(total_amount_raw) or Decimal("0.00")
        base_installment = (total_dec / Decimal(installments)).quantize(
            Decimal("0.01"), rounding=ROUND_DOWN
        )
        remainder_cents = int(
            ((total_dec - base_installment * installments) * 100).to_integral_value()
        )
        first_parcel_val = base_installment + (
            Decimal("0.01") if remainder_cents > 0 else Decimal("0.00")
        )

        with col_val_ins:
            label_metric = "Valor da parcela" if installments == 1 else "Parcela base"
            delta_txt = (
                f"1ª: {_format_brl(first_parcel_val)} (ajuste centavos)"
                if remainder_cents > 0
                else None
            )
            st.metric(label_metric, _format_brl(base_installment), delta=delta_txt)

        last_due_date = _add_months(date_register, installments - 1)
        period_txt = (
            date_register.strftime("%d/%m/%Y")
            if installments == 1
            else f"{date_register.strftime('%d/%m/%Y')} → {last_due_date.strftime('%d/%m/%Y')}"
        )

        st.markdown(
            f"""
            <div class="expense-preview">
              <strong>Prévia:</strong> {category or "Sem categoria"} &nbsp;|&nbsp;
              <strong>Total:</strong> {_format_brl(total_dec)} &nbsp;|&nbsp;
              <strong>Parcelas:</strong> {installments}x &nbsp;|&nbsp;
              <strong>Período:</strong> {period_txt}
            </div>
            """,
            unsafe_allow_html=True,
        )

        send = st.button("Salvar gasto", type="primary", width="stretch")

    if not send:
        return

    errors: list[str] = []
    if not isinstance(date_register, date):
        errors.append("Informe uma data válida.")
    if not _is_non_empty_str(description):
        errors.append("Informe uma descrição.")
    if not _is_non_empty_str(category):
        errors.append("Selecione ou digite uma categoria.")
    if total_dec <= Decimal("0.00"):
        errors.append("Informe um valor total maior que R$ 0,00.")

    if errors:
        st.error(" • " + "\n • ".join(errors))
        return

    try:
        inserted = database.insert_expense_installments(
            first_date=date_register,
            description=description.strip(),
            category=category,
            total_amount=float(total_dec),
            num_installments=installments,
        )
        get_categories.clear()
    except MySQLError as exc:
        st.error(f"Erro ao salvar no MySQL: {exc}")
    else:
        st.session_state["reset_form"] = True
        st.session_state["flash_success"] = True
        st.session_state["flash_inserted_count"] = inserted or installments
        st.rerun()


main()