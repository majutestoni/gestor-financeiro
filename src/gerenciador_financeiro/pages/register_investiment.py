from datetime import date
from decimal import Decimal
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
    return database.search_assets_investiment(query, limit=100)


st.set_page_config(
    page_title="Registro Investimento",
    page_icon="💲",
    layout="wide",
)

st.title("Registro 💲")
st.caption("Lugar para registrar movimentações")

if st.session_state.pop("reset_form", False):
    st.session_state["form_date"] = date.today()
    st.session_state["form_asset"] = None
    st.session_state["form_class"] = None
    st.session_state["form_value"] = 0.0
    st.session_state["form_quantity"] = 0

if st.session_state.pop("flash_success", False):
    st.success("Formulário válido")

# Fora do form para reagir em tempo real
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

selected_class = st.selectbox(
    "Classe (selecione ou digite uma nova)",
    options=ASSET_CLASSES,
    index=None,
    placeholder="Ex.: Ações, FII, Renda Fixa, Tesouro Direto...",
    accept_new_options=True,
    key="form_class",
)
class_investiment = (selected_class or "").strip()

col_date, col_val, col_qty, col_total = st.columns([2, 2, 1.5, 2])
with col_date:
    dateRegister = st.date_input("Data", key="form_date")
with col_val:
    amount_unit = st.number_input(
        "Valor unitário",
        min_value=0.0,
        step=0.01,
        format="%.2f",
        key="form_value",
    )
with col_qty:
    quantity = st.number_input("Quantidade", min_value=0, key="form_quantity")

total_decimal = (Decimal(str(amount_unit)) * Decimal(str(quantity))).quantize(
    Decimal("0.01")
)

with col_total:
    st.metric("Total da operação", f"R$ {total_decimal:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

send = st.button("Enviar")

if send:
    fields_ok = (
        is_valid_input(dateRegister)
        and is_valid_input(asset)
        and is_valid_input(class_investiment)
        and is_valid_input(amount_unit)
        and is_valid_input(quantity)
    )

    if fields_ok:
        try:
            amount = float(total_decimal)
            database.insert_investiment(
                dateRegister, asset, class_investiment, amount_unit, quantity, amount
            )
            get_assets.clear()
        except MySQLError as exc:
            st.error(f"Erro ao salvar no MySQL: {exc}")
        else:
            st.session_state["reset_form"] = True
            st.session_state["flash_success"] = True
            st.rerun()
    else:
        st.error("Campos precisam ser preenchidos")