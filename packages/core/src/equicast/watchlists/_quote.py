"""The figures shown for one watched symbol."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WatchlistQuote:
    """The latest figures of a symbol; anything not known yet is ``None``.

    ``price``, ``market_cap`` and the 52-week range are in ``currency``, the user's own.
    ``base_price`` is in ``base_currency``, the one the market quotes, and is left empty when
    that is the user's. The changes and the dividend yield are in percent, and ``trend`` holds
    weekly closes over the last year as the market quotes them, for drawing its shape.
    ``since_added_pct`` compares the price with the one when added, in the market's currency.
    ``history_pending`` marks a symbol whose chart has not been downloaded yet.
    """

    symbol: str
    name: str = ""
    currency: str = ""
    price: float | None = None
    base_currency: str = ""
    base_price: float | None = None
    change_day_pct: float | None = None
    change_1w_pct: float | None = None
    change_1m_pct: float | None = None
    change_1y_pct: float | None = None
    market_cap: float | None = None
    pe_ratio: float | None = None
    dividend_yield: float | None = None
    week52_low: float | None = None
    week52_high: float | None = None
    trend: tuple[float, ...] = ()
    history_pending: bool = False
    ex_dividend_date: str = ""
    instrument_type: str = ""
    website: str = ""
    since_added_pct: float | None = None
