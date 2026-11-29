"""Vendor-neutral market data interface."""

__version__ = "0.1.0"

from equicast_market.errors import MarketDataError
from equicast_market.models import (
    CompanyProfile,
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
    SplitEvent,
)
from equicast_market.provider import MarketDataProvider

__all__ = [
    "CompanyProfile",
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
    "RatingEvent",
    "SplitEvent",
    "__version__",
]
