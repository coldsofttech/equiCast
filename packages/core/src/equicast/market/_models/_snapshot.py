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
    volume_24h: float | None = None  # a cryptocurrency's volume over the last day
    circulating_supply: float | None = None  # a cryptocurrency's coins in circulation
    expiry: float | None = None  # a future's contract expiry, in Unix seconds
    open_interest: float | None = None  # a future's open contracts
    sector: str = ""
    industry: str = ""
    quote_type: str = ""  # the vendor's kind of instrument, such as EQUITY or ETF
    price_time: float | None = None  # when the price last traded, in Unix seconds
