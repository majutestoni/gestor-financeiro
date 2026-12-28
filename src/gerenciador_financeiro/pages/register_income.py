from datetime import date
from mysql.connector import Error as MySQLError
import streamlit as st
from gerenciador_financeiro import database

TYPE_OPTIONS: list[str] = ["S", "J", "D", "O"]
TYPE_LABELS: dict[str, str] = {
    "S": "Salário",
    "J": "Juros sobre capital próprio",
    "D": "Dividendos",
    "O": "Dividendos",
}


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
def get_assets(query: str = "") -> list[str]:
    return database.search_assets(query, limit=100)


st.set_page_config(page_title="Registro Entrada", page_icon="➕", layout="wide")
st.title("Registro Entrada➕")
st.caption("Lugar para registrar movimentações")

if st.session_state.pop("reset_form", False):
    st.session_state["form_date"] = date.today()
    st.session_state["form_description"] = ""
    st.session_state["form_asset"] = None
    st.session_state["form_type"] = None
    st.session_state["form_value"] = 0.0

if st.session_state.pop("flash_success", False):
    st.success("Formulário válido")

# Carrega ativos cadastrados (fora do st.form para aceitar novos valores na hora)
assets = get_assets("")
selected_asset = st.selectbox(
    "Ativo (selecione ou digite um novo)",
    options=assets,
    index=None,
    placeholder="Digite para buscar ou cadastrar...",
    accept_new_options=True,
    key="form_asset",
)
asset = (selected_asset or "").strip().upper()

with st.form("form_register", clear_on_submit=False):
    dateRegister = st.date_input("Data", key="form_date")
    description = st.text_input("Descrição", key="form_description")

    col_type, col_amount = st.columns([2, 4])
    with col_type:
        type_code = st.selectbox(
            "Tipo",
            options=TYPE_OPTIONS,
            index=None,
            placeholder="Escolha",
            format_func=lambda code: f"{code} — {TYPE_LABELS[code]}",
            key="form_type",
            help="S: Salário | J: Juros s/ capital | D ou O: Dividendos",
        )
    with col_amount:
        amount = st.number_input(
            "Valor",
            min_value=0.0,
            step=0.01,
            format="%.2f",
            key="form_value",
        )

    send = st.form_submit_button("Enviar")

if send:
    typeRegister = type_code if type_code in TYPE_OPTIONS else None
    fields_ok = (
        is_valid_input(dateRegister)
        and is_valid_input(asset)
        and typeRegister is not None
        and is_valid_input(amount)
    )

    if fields_ok:
        try:
            database.insert_income(
                dateRegister, description, asset, typeRegister, amount
            )
            get_assets.clear()
        except MySQLError as exc:
            st.error(f"Erro ao salvar no MySQL: {exc}")
        else:
            st.session_state["reset_form"] = True
            st.session_state["flash_success"] = True
            st.rerun()
    else:
        if typeRegister is None:
            st.error("Selecione um Tipo válido (S, J, D ou O).")
        else:
            st.error("Campos precisam ser preenchidos")