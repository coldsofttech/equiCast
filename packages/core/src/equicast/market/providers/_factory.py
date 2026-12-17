"""Builds the provider a setting names."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.market._provider import MarketDataProvider
    from equicast.market._settings import CacheTtls
    from equicast.market.providers._enums import Provider


def create_provider(
    provider: Provider, cache_directory: Path, ttls: CacheTtls | None = None
) -> MarketDataProvider:
    """Return the provider for a setting, cached in the market database in ``cache_directory``.

    ``ttls`` says how long each kind of answer is kept; the defaults apply if it is left out.

    Raises:
        ImportError: If the provider's extra is not installed.
    """
    from equicast.market._cache import CachedProvider
    from equicast.market._settings import CacheTtls
    from equicast.market.providers._enums import Provider

    if provider is Provider.YAHOO_FINANCE:
        from equicast.market.providers.yfinance import _YahooProvider

        return CachedProvider(_YahooProvider(), cache_directory, ttls or CacheTtls())
    raise ValueError(f"unsupported provider: {provider}")  # pragma: no cover
