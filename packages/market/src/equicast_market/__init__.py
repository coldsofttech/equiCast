"""Vendor-neutral market data interface."""

__version__ = "0.1.0"

from equicast_market.errors import MarketDataError
from equicast_market.models import (
    CompanyProfile,
    Fundamentals,
    Instrument,
    InstrumentDetails,
    IntradayBar,
    IntradaySeries,
    NewsArticle,
    Officer,
    PriceBar,
    Quote,
)
from equicast_market.provider import MarketDataProvider

__all__ = [
    "CompanyProfile",
    "Fundamentals",
    "Instrument",
    "InstrumentDetails",
    "IntradayBar",
    "IntradaySeries",
    "MarketDataError",
    "MarketDataProvider",
    "NewsArticle",
    "Officer",
    "PriceBar",
    "Quote",
    "__version__",
]
