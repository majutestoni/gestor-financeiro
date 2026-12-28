from decimal import Decimal
import pandas as pd
import streamlit as st

from gerenciador_financeiro.database import (
    criar_tabelas,
    listar_gastos,
    listar_investimentos,
    listar_receitas
)

def rodar_sistema() -> None:
    criar_tabelas()
    
    receitas = listar_receitas()
    gastos = listar_gastos()
    investimentos = listar_investimentos()
    
    total_receitas = sum((r.valor for r in receitas), Decimal("0.00"))
    total_gastos = sum((g.valor for g in gastos), Decimal("0.00"))
    total_investimentos = sum((i.valor_total for i in investimentos), Decimal("0.00"))

    print(f"Receitas ({len(receitas)}): R$ {total_receitas}")
    print(f"Gastos ({len(gastos)}): R$ {total_gastos}")
    print(f"Investimentos ({len(investimentos)}): R$ {total_investimentos}")
    
if __name__ == "__main__":
    rodar_sistema()