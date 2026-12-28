from decimal import Decimal
import pandas as pd
import streamlit as st

from gerenciador_financeiro.database import (
    criar_tabelas,
    listar_gastos,
    listar_investimentos,
    listar_receitas
)

def formatar_brl(valor: Decimal | float | int) -> str:
    decimal_val = Decimal(str(valor))
    texto = f"{decimal_val:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")
    
st.set_page_config(
    page_title="Gestor financeiro",
    page_icon="💰",
    layout="wide"
)


register = st.Page("pages/register_income.py", title="Registro Entrada", icon=":material/bar_chart:")
register = st.Page("pages/register_expense.py", title="Registro Gasto", icon=":material/bar_chart:")
register = st.Page("pages/register_investiment.py", title="Registro Investimento", icon=":material/bar_chart:")

criar_tabelas()

st.title("💰 Gestor financeiro")
st.caption("Visão geral de receitas, gastos e investimentos")


receitas = listar_receitas()
gastos = listar_gastos()
investimentos = listar_investimentos()

total_receitas = sum((r.valor for r in receitas), Decimal("0.00"))
total_gastos = sum((r.valor for r in gastos), Decimal("0.00"))
total_investimentos = sum((r.valor_total for r in investimentos), Decimal("0.00"))
saldo_liquido = total_receitas - total_gastos - total_investimentos

col1, col2, col3, col4 = st.columns(4)
col1.metric("Receitas", formatar_brl(total_receitas))
col2.metric("Gastos", formatar_brl(total_gastos))
col3.metric("Investimentos", formatar_brl(total_investimentos))
col4.metric("Saldo líquido", formatar_brl(saldo_liquido))

st.divider()


if gastos:
    df_gastos = pd.DataFrame([
        {
            "Id": l.id,
            "Data": l.data,
            "Descriçaão": l.descricao,
            "Categoria": l.categoria,
            "Valor (R$)": l.valor
        }
        for l in gastos
    ])
    
    categorias = ["Todas"] + sorted(df_gastos["Categoria"].dropna().unique().tolist())
    categoria_selecionada = st.selectbox("Filtrar por categoria", categorias)

    if categoria_selecionada != "Todas":
        df_exibido = df_gastos[df_gastos["Categoria"] == categoria_selecionada]
    else:
        df_exibido = df_gastos
        
    st.dataframe(df_exibido, use_container_width=True, hide_index=True)
else:
    st.info("Nenhum gasto encontrado na tabela 'gastos'.")
    
if receitas:
    df = pd.DataFrame([
        {
            "Id": l.id,
            "Data": l.data,
            "Descriçaão": l.descricao,
            "Ativo": l.ativo,
            "Tipo": l.tipo,
            "Valor (R$)": l.valor
        }
        for l in receitas
    ])
    
    categorias = ["Todas"] + sorted(df["Ativo"].dropna().unique().tolist())
    categoria_selecionada = st.selectbox("Filtrar por ativo", categorias)

    if categoria_selecionada != "Todas":
        df_exibido = df[df["Ativo"] == categoria_selecionada]
    else:
        df_exibido = df
        
    st.dataframe(df_exibido, use_container_width=True, hide_index=True)
else:
    st.info("Nenhum gasto encontrado na tabela 'receitas'.")
    
if investimentos:
    df = pd.DataFrame([
        {
            "Id": l.id,
            "Data": l.data,
            "Ativo": l.ativo,
            "Classe": l.classe,
            "Valor unitario": l.valor_unitario,
            "Valor (R$)": l.valor_total
        }
        for l in investimentos
    ])
    
    categorias = ["Todas"] + sorted(df["Ativo"].dropna().unique().tolist())
    categoria_selecionada = st.selectbox("Filtrar por ativo", categorias)

    if categoria_selecionada != "Todas":
        df_exibido = df[df["Ativo"] == categoria_selecionada]
    else:
        df_exibido = df
        
    st.dataframe(df_exibido, use_container_width=True, hide_index=True)
else:
    st.info("Nenhum gasto encontrado na tabela 'investimentos'.")