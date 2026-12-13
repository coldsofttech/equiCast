"""The errors the market data providers raise."""

from __future__ import annotations

from equicast.errors._base import EquiCastError


class MarketDataError(EquiCastError):
    """Raised when a market data vendor cannot be reached or returns unusable data."""


class RateLimitError(MarketDataError):
    """Raised when a market data vendor refuses requests for now because there were too many."""
