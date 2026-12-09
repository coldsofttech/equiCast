"""Vendor-neutral market data interface."""

__version__ = "0.1.0"

import typing as _typing
from importlib import import_module as _import_module

from equicast_market import _logs as _logs  # attaches the NullHandler

if _typing.TYPE_CHECKING:
    from equicast_market._errors import MarketDataError, RateLimitError
    from equicast_market._icons import domain_of
    from equicast_market._models import (
        CompanyProfile,
        Dividend,
        EarningsEvent,
        Fundamentals,
        FundFacts,
        Instrument,
        InstrumentDetails,
        IntradayBar,
        IntradaySeries,
        MarketEvent,
        NewsArticle,
        Officer,
        PriceBar,
        Quote,
        RatingEvent,
        Snapshot,
        SplitEvent,
    )
    from equicast_market._provider import MarketDataProvider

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
    "MarketDataError",
    "MarketDataProvider",
    "MarketEvent",
    "NewsArticle",
    "Officer",
    "PriceBar",
    "Quote",
    "RateLimitError",
    "RatingEvent",
    "Snapshot",
    "SplitEvent",
    "__version__",
    "domain_of",
]

_MODULES = {
    "MarketDataError": "equicast_market._errors",
    "RateLimitError": "equicast_market._errors",
    "MarketDataProvider": "equicast_market._provider",
    "domain_of": "equicast_market._icons",
}


def __getattr__(name: str) -> _typing.Any:
    if name in __all__ and name != "__version__":
        return getattr(_import_module(_MODULES.get(name, "equicast_market._models")), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
