"""Errors raised by market data providers."""


class MarketDataError(Exception):
    """Raised when a market data vendor cannot be reached or returns unusable data."""


class RateLimitError(MarketDataError):
    """Raised when a market data vendor refuses requests for now because there were too many."""
