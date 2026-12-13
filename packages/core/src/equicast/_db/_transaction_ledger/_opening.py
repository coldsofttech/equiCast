"""The opening balance of a holding."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._transactions import _TradeRow


def _opening(
    pie_id: int,
    pie_name: str,
    ticker: str,
    trade_date: str,
    quantity: float,
    cost_price: float,
    price: float,
    currency: str,
    fx_rate: float | None,
) -> _TradeRow:
    from equicast._db._transactions import _TradeRow

    return _TradeRow(
        -(pie_id + 1),
        pie_id,
        pie_name,
        ticker,
        trade_date,
        "BUY",
        quantity,
        price,
        currency,
        fx_rate,
        cost_price,
        None,
        None,
        True,
    )
