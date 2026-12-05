"""Vendor-neutral market data interface."""

__version__ = "0.1.0"

from importlib import import_module
from typing import TYPE_CHECKING, Any

from equicast_market import logs as _logs  # noqa: F401  (attaches the NullHandler)

if TYPE_CHECKING:
    from equicast_market.errors import MarketDataError, RateLimitError
    from equicast_market.models import (
        CompanyProfile,
        Dividend,
        EarningsEvent,
        FundFacts,
        Fundamentals,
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
    from equicast_market.provider import MarketDataProvider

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
]

_MODULES = {
    "MarketDataError": "equicast_market.errors",
    "RateLimitError": "equicast_market.errors",
    "MarketDataProvider": "equicast_market.provider",
}


def __getattr__(name: str) -> Any:
    if name in __all__ and name != "__version__":
        return getattr(import_module(_MODULES.get(name, "equicast_market.models")), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
