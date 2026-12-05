"""What the Screener returns."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScreenerRow:
    """One instrument the Screener found."""

    symbol: str
    name: str
    instrument_type: str
    exchange: str
    region: str
    currency: str
    price: float | None
    change_percent: float | None
    market_cap_usd: float | None
    pe_ratio: float | None
    dividend_yield: float | None
    cagr: float | None = None
    avg_volume: float | None = None
    volatility: float | None = None  # percent a year, over the last year
    expiry: float | None = None  # a future's contract expiry, in Unix seconds
    website: str = ""
    trend: tuple[float, ...] = ()  # weekly closes over the last year, oldest first


@dataclass(frozen=True)
class ScreenerPage:
    """A page of matches and how many there are in all."""

    rows: tuple[ScreenerRow, ...]
    total: int
