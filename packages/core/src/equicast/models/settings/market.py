"""How an account gets and shows market data."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NewsWindow:
    """How many days of news an account can choose to see."""

    days: int
    name: str


@dataclass(frozen=True)
class MarketSettings:
    """Provider, news window, default price series and live refresh rate."""

    market_provider: str = "yahoo_finance"
    news_days: int = 30
    default_period: str = "MAX"
    live_refresh_minutes: int = 5
