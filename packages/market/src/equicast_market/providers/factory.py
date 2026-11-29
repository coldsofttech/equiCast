"""Builds the provider a setting names."""

from pathlib import Path

from equicast_market.provider import MarketDataProvider
from equicast_market.providers.enums import Provider


def create_provider(provider: Provider, cache_directory: Path) -> MarketDataProvider:
    """Return the provider for a setting, kept in an on-disk cache under ``cache_directory``.

    Raises:
        ImportError: If the provider's extra is not installed.
    """
    from equicast_market.cache import CachedProvider

    if provider is Provider.YAHOO_FINANCE:
        from equicast_market.providers.yfinance import YahooProvider

        return CachedProvider(YahooProvider(), cache_directory)
    raise ValueError(f"unsupported provider: {provider}")  # pragma: no cover
