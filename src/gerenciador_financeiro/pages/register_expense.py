from datetime import date
from gerenciador_financeiro import database
from mysql.connector import Error as MySQLError
import streamlit as st


def is_valid_input(value) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, date):
        return True
    if isinstance(value, (int, float)):
        return value > 0
    return False


@st.cache_data(ttl=60)
def get_categories(term: str = "") -> list[str]:
    return database.search_categoria(term, limit=100)


st.set_page_config(
    page_title="Registro Gasto",
    page_icon="➖",
    layout="wide",
)

st.title("Registro Gasto➖")
st.caption("Lugar para registrar movimentações")

if st.session_state.pop("reset_form", False):
    st.session_state["form_date"] = date.today()
    st.session_state["form_description"] = ""
    st.session_state["form_type"] = None
    st.session_state["form_value"] = 0.0

if st.session_state.pop("flash_success", False):
    st.success("Formulário válido")

# Fora do form para buscar/filtrar categorias existentes ou digitar uma nova
categories = get_categories("")
selected_category = st.selectbox(
    "Categoria (selecione ou digite uma nova)",
    options=categories,
    index=None,
    placeholder="Digite para buscar ou cadastrar...",
    accept_new_options=True,
    key="form_type",
)
category = (selected_category or "").strip()

with st.form("form_register", clear_on_submit=False):
    dateRegister = st.date_input("Data da 1ª parcela", key="form_date")
    description = st.text_input("Descrição", key="form_description")

    col_amount, col_parcels = st.columns([3, 1])
    with col_amount:
        total_amount = st.number_input(
            "Valor total",
            min_value=0.0,
            step=0.01,
            format="%.2f",
            key="form_value",
        )
    with col_parcels:
        installments = st.number_input(
            "Parcelas",
            min_value=1,
            max_value=120,
            step=1,
            key="form_installments",
        )

    send = st.form_submit_button("Enviar")

if send:
    fields_ok = (
        is_valid_input(dateRegister)
        and is_valid_input(description)
        and is_valid_input(category)
        and is_valid_input(total_amount)
        and int(installments) >= 1
    )

    if fields_ok:
        try:
            inserted = database.insert_expense_installments(
                first_date=dateRegister,
                description=description,
                category=category,
                total_amount=total_amount,
                num_installments=int(installments),
            )
            get_categories.clear()
        except MySQLError as exc:
            st.error(f"Erro ao salvar no MySQL: {exc}")
        else:
            st.session_state["reset_form"] = True
            st.session_state["flash_success"] = True
            st.rerun()
    else:
        st.error("Campos precisam ser preenchidos")