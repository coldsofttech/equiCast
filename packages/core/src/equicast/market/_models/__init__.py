"""Market data models."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market._models._company_profile import CompanyProfile
    from equicast.market._models._dividend import Dividend
    from equicast.market._models._fund_facts import FundFacts
    from equicast.market._models._fund_holdings import (
        AssetAllocation,
        FundHolding,
        FundHoldings,
        SectorWeight,
    )
    from equicast.market._models._fundamentals import Fundamentals
    from equicast.market._models._instrument import Instrument
    from equicast.market._models._instrument_details import InstrumentDetails
    from equicast.market._models._intraday_bar import IntradayBar
    from equicast.market._models._intraday_series import IntradaySeries
    from equicast.market._models._market_event import (
        EarningsEvent,
        MarketEvent,
        RatingEvent,
        SplitEvent,
    )
    from equicast.market._models._news_article import NewsArticle
    from equicast.market._models._officer import Officer
    from equicast.market._models._price_bar import PriceBar
    from equicast.market._models._quote import Quote
    from equicast.market._models._snapshot import Snapshot

_PACKAGE = "equicast.market._models"

# Each name is imported from its module on first access, so importing the package loads none.
_LAZY = {
    "AssetAllocation": "_fund_holdings",
    "FundHolding": "_fund_holdings",
    "FundHoldings": "_fund_holdings",
    "SectorWeight": "_fund_holdings",
    "CompanyProfile": "_company_profile",
    "Dividend": "_dividend",
    "EarningsEvent": "_market_event",
    "FundFacts": "_fund_facts",
    "Fundamentals": "_fundamentals",
    "Instrument": "_instrument",
    "InstrumentDetails": "_instrument_details",
    "IntradayBar": "_intraday_bar",
    "IntradaySeries": "_intraday_series",
    "MarketEvent": "_market_event",
    "NewsArticle": "_news_article",
    "Officer": "_officer",
    "PriceBar": "_price_bar",
    "Quote": "_quote",
    "RatingEvent": "_market_event",
    "Snapshot": "_snapshot",
    "SplitEvent": "_market_event",
}

__all__ = [
    "AssetAllocation",
    "CompanyProfile",
    "Dividend",
    "EarningsEvent",
    "FundFacts",
    "FundHolding",
    "FundHoldings",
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
    "SectorWeight",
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
