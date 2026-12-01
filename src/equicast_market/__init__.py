"""Vendor-neutral market data interface."""

__version__ = "0.1.0"

from equicast_market import logs as _logs  # noqa: F401  (attaches the NullHandler)
from equicast_market.errors import MarketDataError, RateLimitError
from equicast_market.models import (
    CompanyProfile,
    Dividend,
    EarningsEvent,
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
