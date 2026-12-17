"""Row types of the ``holdings`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast._db.models import HoldingTable


class HoldingRow(NamedTuple):
    """A ``holdings`` row."""

    id: int
    account_id: int
    ticker: str
    name: str
    exchange: str
    instrument_type: str
    website: str
    quantity: float
    average_price: float
    currency: str = ""
    delisted: bool = False
    delisted_checked: str = ""


def _row(holding: HoldingTable) -> HoldingRow:
    return HoldingRow(
        holding.id,
        holding.account_id,
        holding.ticker,
        holding.name,
        holding.exchange,
        holding.instrument_type,
        holding.website,
        holding.quantity,
        holding.average_price,
        holding.currency,
        bool(holding.delisted),
        holding.delisted_checked or "",
    )
