"""Vendor-neutral market data interface."""

__version__ = "0.1.0"

from equicast_market.errors import MarketDataError
from equicast_market.models import (
    CompanyProfile,
    Dividend,
    EarningsEvent,
    Fundamentals,
    Instrument,
    InstrumentDetails,
    IntradayBar,
    IntradaySeries,
    Listing,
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
    "Listing",
    "MarketDataError",
    "MarketDataProvider",
    "MarketEvent",
    "NewsArticle",
    "Officer",
    "PriceBar",
    "Quote",
    "RatingEvent",
    "Snapshot",
    "SplitEvent",
    "__version__",
]
