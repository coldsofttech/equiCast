"""Snapshot model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Snapshot:
    """The figures the Screener shows for one instrument, as of the vendor's latest quote.

    The market cap (the net assets, for a fund) is in the quote currency's main unit (pounds, not
    pence), and the day change and dividend yield are in percent.
    """

    symbol: str
    name: str = ""
    exchange: str = ""
    currency: str = ""
    price: float | None = None
    change_percent: float | None = None
    market_cap: float | None = None
    pe_ratio: float | None = None
    dividend_yield: float | None = None
    average_volume: float | None = None
    sector: str = ""
    industry: str = ""
