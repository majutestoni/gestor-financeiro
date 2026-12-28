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
    page_title="Registro Investimento",
    page_icon="💲",
    layout="wide"
)

st.title("Registro 💲")
st.caption("Lugar para registrar movimentações")

if st.session_state.pop("reset_form", False):
    st.session_state["form_date"] = date.today()
    st.session_state["form_asset"] = ""
    st.session_state["form_class"] = ""
    st.session_state["form_value"] = 0.0
    st.session_state["form_quantity"] = 0

if st.session_state.pop("flash_success", False):
    st.success("Formulário válido")

with st.form("form_register", clear_on_submit=False):
    dateRegister = st.date_input("Data", key="form_date")
    asset = st.text_input("Ativo", key="form_asset")
    class_investiment = st.text_input("Classe", key="form_class")
    amount_unit = st.number_input(
        "Valor",
        min_value=0.0,
        step=0.01,
        format="%.2f",
        key="form_value",
    )
    quantity = st.number_input("Quantidade", min_value=0, key="form_quantity")
    
    send = st.form_submit_button("Enviar")
    
if send :
    fields_ok = (
            is_valid_input(dateRegister)
            and is_valid_input(asset)
            and is_valid_input(amount_unit)
            and is_valid_input(quantity)
        )
    
    if fields_ok:
        try:
            amount = amount_unit * quantity
            database.insert_investiment(dateRegister, asset, class_investiment, amount_unit, quantity, amount)
            st.success("Formulário válido")
            st.session_state["reset_form"] = True
            st.session_state["flash_success"] = True
            st.rerun()
        except MySQLError as exp:
            st.error(f"Erro ao salvar no MySQL: {exc}") 

    else:
        st.error("Campos precisam ser preenchidos")