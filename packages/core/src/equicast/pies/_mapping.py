from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast._db import PieHoldingRow, PieRow
    from equicast.models import Pie, PieHolding


def _pie_from_row(row: PieRow) -> Pie:
    from equicast.models import Pie

    return Pie(
        id=row.id,
        account_id=row.account_id,
        name=row.name,
        description=row.description,
        icon=row.icon,
    )


def _holdings_from_rows(
    rows: list[PieHoldingRow], price_of: Callable[[str], float | None] | None
) -> list[PieHolding]:
    """Map rows to holdings, adding each one's actual weight and drift from its target.

    A holding with no quantity is worth nothing and needs no price. One with a quantity but no
    known price has no value, weight or drift, and is left out of the pie's total.
    """
    from equicast.models import PieHolding

    prices: list[float | None] = []
    values: list[float | None] = []
    for row in rows:
        price = price_of(row.symbol) if price_of is not None and row.quantity > 0 else None
        prices.append(price)
        if row.quantity <= 0:
            values.append(0.0)
        else:
            values.append(None if price is None else row.quantity * price)
    total = sum(value for value in values if value is not None)
    holdings = []
    for row, price, value in zip(rows, prices, values, strict=True):
        actual = None if value is None else (value / total * 100 if total > 0 else 0.0)
        holdings.append(
            PieHolding(
                id=row.id,
                pie_id=row.pie_id,
                symbol=row.symbol,
                target_pct=row.target_pct,
                quantity=row.quantity,
                average_price=row.average_price,
                price=price,
                value=value,
                actual_pct=None if actual is None else round(actual, 2),
                drift_pct=None if actual is None else round(actual - row.target_pct, 2),
            )
        )
    return holdings
