"""A pie and its holdings as read from the database."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast._db.models import PieHoldingTable, PieTable


class PieRow(NamedTuple):
    """A ``pies`` row."""

    id: int
    account_id: int
    name: str
    description: str
    icon: str | None


class PieHoldingRow(NamedTuple):
    """A ``pie_holdings`` row."""

    id: int
    pie_id: int
    symbol: str
    quantity: float
    average_price: float
    target_pct: float


def _row(pie: PieTable) -> PieRow:
    return PieRow(pie.id, pie.account_id, pie.name, pie.description, pie.icon)


def _holding_row(holding: PieHoldingTable) -> PieHoldingRow:
    return PieHoldingRow(
        holding.id,
        holding.pie_id,
        holding.symbol,
        holding.quantity,
        holding.average_price,
        holding.target_pct,
    )
