"""What a screen filters on."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScreenFilter:
    """What to look for and how to order and page what is found.

    A bound or filter left as ``None`` is not applied. Market cap is in US dollars (the fund size
    for an ETF or fund), the day change, the dividend yield and the one-year growth (``cagr_min``)
    are in percent, and ``text`` matches part of a symbol or name. A company listed on several
    exchanges is shown once, on its main exchange, unless ``include_duplicates`` is set.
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
    cagr_min: float | None = None
    change_min: float | None = None
    change_max: float | None = None
    sort: str = "market_cap"
    ascending: bool = False
    offset: int = 0
    size: int = 25
