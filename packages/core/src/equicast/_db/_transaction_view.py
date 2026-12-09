"""Running balances, realised profit or loss, filtering and sorting of a holding's trades."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._transactions import _TradeRow

_SORT_KEYS = (
    "date",
    "side",
    "quantity",
    "price",
    "fx_rate",
    "cost_price",
    "total_value",
    "balance",
)


def _annotate(rows: list[_TradeRow]) -> list[_TradeRow]:
    """Add the shares held after each trade and the profit or loss a sell realised.

    Each position (the account itself, or one pie) is replayed oldest first; a sell realises its
    price against the average cost of the shares held at that moment.
    """
    held: dict[tuple[str, int], tuple[float, float]] = {}
    done: dict[int, _TradeRow] = {}
    order = sorted(
        range(len(rows)), key=lambda i: (rows[i].trade_date, abs(rows[i].id), rows[i].ticker)
    )
    for index in order:
        row = rows[index]
        key = (row.ticker, row.pie_id)
        quantity, average = held.get(key, (0.0, 0.0))
        realised = None
        if row.side == "BUY":
            total = quantity + row.quantity
            average = (quantity * average + row.quantity * row.cost_price) / total
            quantity = total
        else:
            realised = (row.cost_price - average) * row.quantity
            quantity = max(quantity - row.quantity, 0.0)
        held[key] = (quantity, average)
        done[index] = row._replace(balance=round(quantity, 8), realised=realised)
    return [done[index] for index in range(len(rows))]


def _value(row: _TradeRow, key: str) -> float | str:
    if key == "side":
        return row.side
    if key == "total_value":
        return row.quantity * row.cost_price
    if key == "fx_rate":
        return row.fx_rate or 0.0
    if key == "date":
        return row.trade_date
    return float(getattr(row, key))


def _arrange(
    rows: list[_TradeRow], side: str | None, sort: str, ascending: bool
) -> list[_TradeRow]:
    """Keep only ``side`` trades (all when ``None``) and order them by ``sort``."""
    kept = [r for r in rows if side is None or r.side == side]
    kept.sort(key=lambda r: (_value(r, sort), r.trade_date, r.ticker, r.id), reverse=not ascending)
    return kept
