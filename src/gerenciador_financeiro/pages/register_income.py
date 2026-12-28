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

@st.cache_data(ttl=60)
def get_assets(query: str) -> list[str]:
    return database.search_assets(query)
    
st.set_page_config(
    page_title="Registro Entrada",
    page_icon="➕",
    layout="wide"
)

st.title("Registro Entrada➕")
st.caption("Lugar para registrar movimentações")

if st.session_state.pop("reset_form", False):
    st.session_state["form_date"] = date.today()
    st.session_state["form_description"] = ""
    st.session_state["form_asset_query"] = ""
    st.session_state["form_asset_selected"] = ""
    st.session_state["form_type"] = ""
    st.session_state["form_value"] = 0.0

if st.session_state.pop("flash_success", False):
    st.success("Formulário válido")

asset_query = st.text_input("Buscar ativo", key="form_asset_query")
sugestions = get_assets(asset_query)

if sugestions:
    asset_choice = st.selectbox("Ativos já cadastrados",
                                options=[""] + sugestions,
                                key="form_asset_selected")
    asset = asset_choice or asset_query.strip().upper()
else:
    asset = asset_query.strip().upper()

with st.form("form_register", clear_on_submit=False):
    dateRegister = st.date_input("Data", key="form_date")
    description = st.text_input("Descrição", key="form_description")
    typeRegister = st.text_input("Tipo", key="form_type")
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
            and is_valid_input(asset)
            and is_valid_input(typeRegister)
            and is_valid_input(amount)
        )
    
    if fields_ok:
        try:
            database.insert_income(dateRegister, description, asset, typeRegister, amount)
            get_assets.clear()
        except MySQLError as exc:
            st.error(f"Erro ao salvar no MySQL: {exc}") 
        else:
            st.success("Formulário válido")
            st.session_state["reset_form"] = True
            st.session_state["flash_success"] = True
            st.rerun()
    else:
        st.error("Campos precisam ser preenchidos")