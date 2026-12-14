"""The light search an import uses to turn many ISINs into symbols."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market._models import Instrument
    from equicast.market._provider import MarketDataProvider


def _quick_search(provider: MarketDataProvider, query: str, limit: int) -> list[Instrument]:
    """Search without websites and outside the request queue, when the provider can.

    Any other provider gets its usual search. Cached apart from it, as these have no website.

    Raises:
        MarketDataError: If the vendor cannot be reached.
    """
    from equicast.market._cache import CachedProvider
    from equicast.market.providers.yfinance._provider import _YahooProvider

    cached = provider if isinstance(provider, CachedProvider) else None
    vendor = cached._provider if cached is not None else provider
    if not isinstance(vendor, _YahooProvider):
        return provider.search(query, limit)

    def fetch() -> list[Instrument]:
        from equicast.market.providers.yfinance._quick_search import _search_symbols

        return _search_symbols(query, limit)

    if cached is None:
        return fetch()
    return cached._lookup_list("search", query, fetch, limit, "quick")
