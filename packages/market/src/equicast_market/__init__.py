"""Vendor-neutral market data interface."""

__version__ = "0.1.0"

from equicast_market.errors import MarketDataError
from equicast_market.models import Instrument
from equicast_market.provider import MarketDataProvider

__all__ = ["Instrument", "MarketDataError", "MarketDataProvider", "__version__"]
