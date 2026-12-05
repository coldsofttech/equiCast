"""Market data models."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_market.models.company_profile import CompanyProfile
    from equicast_market.models.dividend import Dividend
    from equicast_market.models.fund_facts import FundFacts
    from equicast_market.models.fundamentals import Fundamentals
    from equicast_market.models.instrument import Instrument
    from equicast_market.models.instrument_details import InstrumentDetails
    from equicast_market.models.intraday_bar import IntradayBar
    from equicast_market.models.intraday_series import IntradaySeries
    from equicast_market.models.market_event import (
        EarningsEvent,
        MarketEvent,
        RatingEvent,
        SplitEvent,
    )
    from equicast_market.models.news_article import NewsArticle
    from equicast_market.models.officer import Officer
    from equicast_market.models.price_bar import PriceBar
    from equicast_market.models.quote import Quote
    from equicast_market.models.snapshot import Snapshot

_PACKAGE = "equicast_market.models"

# Each name is imported from its module on first access, so importing the package loads none.
_LAZY = {
    "CompanyProfile": "company_profile",
    "Dividend": "dividend",
    "EarningsEvent": "market_event",
    "FundFacts": "fund_facts",
    "Fundamentals": "fundamentals",
    "Instrument": "instrument",
    "InstrumentDetails": "instrument_details",
    "IntradayBar": "intraday_bar",
    "IntradaySeries": "intraday_series",
    "MarketEvent": "market_event",
    "NewsArticle": "news_article",
    "Officer": "officer",
    "PriceBar": "price_bar",
    "Quote": "quote",
    "RatingEvent": "market_event",
    "Snapshot": "snapshot",
    "SplitEvent": "market_event",
}

__all__ = [
    "CompanyProfile",
    "Dividend",
    "EarningsEvent",
    "FundFacts",
    "Fundamentals",
    "Instrument",
    "InstrumentDetails",
    "IntradayBar",
    "IntradaySeries",
    "MarketEvent",
    "NewsArticle",
    "Officer",
    "PriceBar",
    "Quote",
    "RatingEvent",
    "Snapshot",
    "SplitEvent",
]


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(f"{_PACKAGE}.{module}"), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted([*globals(), *_LAZY])
