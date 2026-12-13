"""How an account gets and shows market data."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NewsWindow:
    """How many days of news an account can choose to see."""

    days: int
    name: str


@dataclass(frozen=True)
class MarketSettings:
    """Provider, news window, default price series, live refresh rate and Screener list.

    ``screener_show_all`` is whether the Screener also lists securities outside the scope; ``None``
    leaves the stored choice as it is. ``risk_view`` is how the risk of a pie or account is shown,
    ``single`` or ``composition``, and is kept the same way.
    """

    market_provider: str = "yahoo_finance"
    news_days: int = 30
    default_period: str = "MAX"
    live_refresh_minutes: int = 5
    screener_show_all: bool | None = None
    risk_view: str | None = None
