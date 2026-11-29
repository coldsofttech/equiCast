"""The market data providers."""

from enum import StrEnum


class Provider(StrEnum):
    """A source of market data."""

    YAHOO_FINANCE = "yahoo_finance"
