from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any


@dataclass
class Receita:
    data: date
    descricao: str
    ativo: str
    tipo: str
    valor: Decimal
    id: int | None = None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Receita":
        return cls(
            id=row["id"],
            data=row["data"],
            descricao=row["descricao"],
            ativo=row["ativo"],
            tipo=row["tipo"],
            valor=Decimal(str(row["valor"])),
        )


@dataclass
class Gasto:
    data: date
    descricao: str
    categoria: str
    valor: Decimal
    id: int | None = None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Gasto":
        return cls(
            id=row["id"],
            data=row["data"],
            descricao=row["descricao"],
            categoria=row["categoria"],
            valor=Decimal(str(row["valor"])),
        )


@dataclass
class Investimento:
    data: date
    ativo: str
    valor_unitario: Decimal
    quantidade: Decimal
    valor_total: Decimal
    classe: str | None = None
    id: int | None = None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Investimento":
        return cls(
            id=row["id"],
            data=row["data"],
            ativo=row["ativo"],
            classe=row.get("classe"),
            valor_unitario=Decimal(str(row["valor_unitario"])),
            quantidade=Decimal(str(row["quantidade"])),
            valor_total=Decimal(str(row["valor_total"])),
        )