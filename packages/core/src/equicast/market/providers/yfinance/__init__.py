"""Yahoo Finance market data provider; needs the ``yfinance`` extra."""

from equicast.market.providers.yfinance._provider import _YahooProvider

__all__ = ["_YahooProvider"]
