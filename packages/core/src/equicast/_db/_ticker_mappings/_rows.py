"""Row types of the ``ticker_mappings`` table."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db.models import TickerMappingTable


@dataclass(frozen=True)
class TickerMappingRow:
    """A saved mapping from a broker's ticker to a market symbol."""

    id: int
    source: str
    source_ticker: str
    isin: str
    symbol: str
    exchange: str
    currency: str
    updated_at: str


def _row(table: TickerMappingTable) -> TickerMappingRow:
    return TickerMappingRow(
        table.id,
        table.source,
        table.source_ticker,
        table.isin,
        table.symbol,
        table.exchange,
        table.currency,
        table.updated_at,
    )
