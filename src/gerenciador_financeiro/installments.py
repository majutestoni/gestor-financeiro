from datetime import date
from decimal import Decimal, ROUND_DOWN


def add_months(base_date: date, months: int) -> date:
    year = base_date.year + (base_date.month - 1 + months) // 12
    month = (base_date.month - 1 + months) % 12 + 1
    last_day = [
        31,
        29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28,
        31, 30, 31, 30, 31, 31, 30, 31, 30, 31,
    ][month - 1]
    return date(year, month, min(base_date.day, last_day))


def build_installments(
    total_amount: float,
    num_installments: int,
    first_date: date,
) -> list[tuple[date, int, int, float]]:
    if num_installments < 1:
        raise ValueError("Número de parcelas deve ser >= 1")

    total = Decimal(str(total_amount)).quantize(Decimal("0.01"))
    base_parcel = (total / Decimal(num_installments)).quantize(
        Decimal("0.01"), rounding=ROUND_DOWN
    )
    cents_left = int(((total - base_parcel * num_installments) * 100).to_integral_value())

    rows = []
    for i in range(num_installments):
        extra = Decimal("0.01") if i < cents_left else Decimal("0.00")
        rows.append((
            add_months(first_date, i),
            i + 1,
            num_installments,
            float(base_parcel + extra),
        ))
    return rows