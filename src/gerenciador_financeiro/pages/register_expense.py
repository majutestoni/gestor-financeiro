import streamlit as st
from datetime import date
from gerenciador_financeiro import database
from mysql.connector import Error as MySQLError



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
    
st.set_page_config(
    page_title="Registro Gasto",
    page_icon="➖",
    layout="wide"
)

st.title("Registro Gasto➖")
st.caption("Lugar para registrar movimentações")

if st.session_state.pop("reset_form", False):
    st.session_state["form_date"] = date.today()
    st.session_state["form_description"] = ""
    st.session_state["form_type"] = ""
    st.session_state["form_value"] = 0.0

if st.session_state.pop("flash_success", False):
    st.success("Formulário válido")

with st.form("form_register", clear_on_submit=False):
    dateRegister = st.date_input("Data", key="form_date")
    description = st.text_input("Descrição", key="form_description")
    category = st.text_input("Categoria", key="form_type")
    amount = st.number_input(
        "Valor",
        min_value=0.0,
        step=0.01,
        format="%.2f",
        key="form_value",
    )
    
    send = st.form_submit_button("Enviar")
    
if send :
    fields_ok = (
            is_valid_input(dateRegister)
            and is_valid_input(description)
            and is_valid_input(category)
            and is_valid_input(amount)
        )
    
    if fields_ok:
        try:
            database.insert_expense(dateRegister, description, category, amount)
            st.success("Formulário válido")
            st.session_state["reset_form"] = True
            st.session_state["flash_success"] = True
            st.rerun()
        except MySQLError as exp:
            st.error(f"Erro ao salvar no MySQL: {exc}") 
    else:
        st.error("Campos precisam ser preenchidos")