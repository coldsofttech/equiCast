"""A disk cache around any market data provider; needs the ``cache`` extra."""

from pathlib import Path

from equicast_market.models import (
    CompanyProfile,
    Fundamentals,
    Instrument,
    InstrumentDetails,
    NewsArticle,
    PriceBar,
)
from equicast_market.provider import MarketDataProvider

DEFAULT_TTL_SECONDS = 24 * 60 * 60
# Raise this when the cached values change shape, so entries from older versions are not reused.
CACHE_VERSION = 6
# News goes stale quickly, so it is kept for far less time than everything else.
NEWS_TTL_SECONDS = 15 * 60


class CachedProvider:
    """Answer repeated searches from disk instead of asking the vendor again.

    Results are kept for ``ttl`` seconds and survive restarts. Failed searches are not cached.
    """

    def __init__(
        self,
        provider: MarketDataProvider,
        directory: Path,
        ttl: float = DEFAULT_TTL_SECONDS,
    ) -> None:
        from diskcache import Cache

        self._provider = provider
        self._ttl = ttl
        self._cache = Cache(str(directory))

    def clear(self) -> None:
        """Forget everything cached, so the next lookups ask the vendor again."""
        self._cache.clear()

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the cached instruments for this search, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "search", query.strip().casefold(), limit)
        cached = self._cache.get(key)
        if cached is not None:
            return list(cached)
        instruments = self._provider.search(query, limit)
        self._cache.set(key, tuple(instruments), expire=self._ttl)
        return instruments

    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return the cached details for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "details", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return cached  # type: ignore[no-any-return]
        found = self._provider.details(symbol)
        if found is not None:
            self._cache.set(key, found, expire=self._ttl)
        return found

    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the cached profile for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "profile", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return cached  # type: ignore[no-any-return]
        found = self._provider.profile(symbol)
        if found is not None:
            self._cache.set(key, found, expire=self._ttl)
        return found

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        """Return the cached figures for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "fundamentals", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return cached  # type: ignore[no-any-return]
        found = self._provider.fundamentals(symbol)
        if found is not None:
            self._cache.set(key, found, expire=self._ttl)
        return found

    def history(self, symbol: str) -> list[PriceBar]:
        """Return the cached daily bars for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "history", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return list(cached)
        prices = self._provider.history(symbol)
        if prices:
            self._cache.set(key, tuple(prices), expire=self._ttl)
        return prices

    def news(self, symbol: str) -> list[NewsArticle]:
        """Return the cached news for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "news", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return list(cached)
        articles = self._provider.news(symbol)
        if articles:
            self._cache.set(key, tuple(articles), expire=min(self._ttl, NEWS_TTL_SECONDS))
        return articles

    def icon(self, website: str) -> bytes | None:
        """Return the cached icon for this website, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "icon", website.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return bytes(cached)
        image = self._provider.icon(website)
        if image is not None:
            self._cache.set(key, image, expire=self._ttl)
        return image
