"""What a screen filters on."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.screener._models._scope import Scope


@dataclass(frozen=True)
class ScreenFilter:
    """What to look for and how to order and page what is found.

    A bound or filter left as ``None`` is not applied. Market cap is in US dollars (the fund size
    for an ETF or fund), the day change, the dividend yield and the one-year growth (``cagr_min``)
    are in percent, and ``text`` matches part of a symbol or name. A company listed on several
    exchanges is shown once, on its main exchange, unless ``include_duplicates`` is set.

    ``scope`` lists only the securities in that scope, so counts, paging, the growth filter and
    the sorts all see just those. It is not applied when no security with figures is in the scope
    (the first step has not finished, or the scope matches nothing), so the list is never empty
    for that reason alone.
    """

    instrument_type: str = "EQUITY"
    region: str | None = None
    exchange: str | None = None
    sector: str | None = None
    industry: str | None = None
    text: str | None = None
    symbols: tuple[str, ...] | None = None  # only these symbols
    base_currency: str | None = None  # a currency pair's first code, such as EUR in EURUSD=X
    quote_currency: str | None = None  # a currency pair's second code, such as USD
    volume_min: float | None = None  # average daily volume
    volume_24h_min: float | None = None  # a cryptocurrency's volume over the last day
    circulating_supply_min: float | None = None  # a cryptocurrency's coins in circulation
    expires_within_days: float | None = None  # a future's contract expires within this many days
    open_interest_min: float | None = None  # a future's open contracts
    include_duplicates: bool = False
    market_cap_min: float | None = None
    market_cap_max: float | None = None
    price_min: float | None = None
    price_max: float | None = None
    pe_max: float | None = None
    dividend_yield_min: float | None = None
    cagr_min: float | None = None
    expense_ratio_max: float | None = None
    fund_family: str | None = None
    fund_category: str | None = None
    fund_age_min: float | None = None  # years since launch
    beta_max: float | None = None
    volatility_max: float | None = None  # percent a year, over the last year
    change_min: float | None = None
    change_max: float | None = None
    sort: str = "market_cap"
    ascending: bool = False
    offset: int = 0
    size: int = 25
    scope: Scope | None = None
