"""Errors raised by market data providers."""


class MarketDataError(Exception):
    """Raised when a market data vendor cannot be reached or returns unusable data."""
