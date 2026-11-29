"""What the Screener filters on, returns and reports."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Listing:
    """A security equiCast knows about, before any figures have been fetched for it."""

    symbol: str
    name: str
    instrument_type: str
    exchange: str = ""
    region: str = ""
    currency: str = ""


@dataclass(frozen=True)
class ScreenFilter:
    """What to look for and how to order and page what is found.

    A bound or filter left as ``None`` is not applied. Market cap is in US dollars (the fund size
    for an ETF or fund), the day change and the dividend yield are in percent, and ``text``
    matches part of a symbol or name. A company listed on several exchanges is shown once, on its
    main exchange, unless ``include_duplicates`` is set.
    """

    instrument_type: str = "EQUITY"
    region: str | None = None
    exchange: str | None = None
    sector: str | None = None
    industry: str | None = None
    text: str | None = None
    include_duplicates: bool = False
    market_cap_min: float | None = None
    market_cap_max: float | None = None
    price_min: float | None = None
    price_max: float | None = None
    pe_max: float | None = None
    dividend_yield_min: float | None = None
    change_min: float | None = None
    change_max: float | None = None
    sort: str = "market_cap"
    ascending: bool = False
    offset: int = 0
    size: int = 25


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


@dataclass(frozen=True)
class ScreenerPage:
    """A page of matches and how many there are in all."""

    rows: tuple[ScreenerRow, ...]
    total: int


@dataclass(frozen=True)
class SyncStatus:
    """Where the refresh of the Screener's data stands."""

    state: str  # "idle", "running" or "failed"
    done: int
    total: int
    last_completed: float | None
    refresh_mode: str
    ready: int
    error: str = ""
    phase: str = "prices"  # while running: "prices", then "profiles" (sector and industry)
