"""A disk cache around any market data provider; needs the ``cache`` extra."""

from __future__ import annotations

from contextlib import contextmanager
from functools import cache
from typing import TYPE_CHECKING, Any

from equicast_market.config import CacheTtls

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from equicast_market.models import (
        CompanyProfile,
        Dividend,
        FundFacts,
        Fundamentals,
        Instrument,
        InstrumentDetails,
        IntradaySeries,
        MarketEvent,
        NewsArticle,
        PriceBar,
        Quote,
        Snapshot,
    )
    from equicast_market.provider import MarketDataProvider

# Raise this when the cached values change shape, so entries from older versions are not reused.
CACHE_VERSION = 13

# A stored value is compressed from this many bytes (once pickled); smaller ones are not worth it.
COMPRESS_FROM = 1024
COMPRESSION_LEVEL = 6
# The ``mode`` diskcache keeps beside each value (0 none, 1 raw, 2 binary, 3 text, 4 pickle). A
# compressed pickle has a mode of its own, so a plain value can never be mistaken for one.
MODE_ZLIB = 5


@cache
def compressed_disk() -> type:
    """Return the ``diskcache`` ``Disk`` that compresses large values with ``zlib``.

    Values stored before compression existed are plain pickles with the usual mode, so they are
    still read as they were.
    """
    import pickle
    import zlib

    from diskcache import UNKNOWN, Disk  # type: ignore[import-untyped]
    from diskcache.core import MODE_BINARY  # type: ignore[import-untyped]

    class CompressedDisk(Disk):  # type: ignore[misc]
        """Compress what gets pickled when that is at least ``COMPRESS_FROM`` bytes long."""

        def store(self, value: Any, read: bool, key: Any = UNKNOWN) -> Any:
            if read or type(value) in (bytes, str, int, float):
                return super().store(value, read, key)
            data = pickle.dumps(value, protocol=self.pickle_protocol)
            if len(data) < COMPRESS_FROM:
                return super().store(value, read, key)
            squeezed = zlib.compress(data, COMPRESSION_LEVEL)
            if len(squeezed) >= len(data):
                return super().store(value, read, key)
            size, _, filename, db_value = super().store(squeezed, False, key)
            return size, MODE_ZLIB, filename, db_value

        def fetch(self, mode: int, filename: Any, value: Any, read: bool) -> Any:
            if mode != MODE_ZLIB:
                return super().fetch(mode, filename, value, read)
            # Small bytes sit in the database; larger ones are a file of their own.
            data = (
                bytes(value)
                if filename is None
                else super().fetch(MODE_BINARY, filename, None, False)
            )
            return pickle.loads(zlib.decompress(data))  # noqa: S301 - our own cache folder

    return CompressedDisk


class DiskStore:
    """A ``diskcache`` folder that keeps no connection open between calls.

    Like the Screener's database, a connection lives only as long as one call, so nothing is left
    open when a user's cache is dropped and the folder can be deleted at any time (Windows will
    not delete an open one).
    """

    def __init__(self, directory: str) -> None:
        self.directory = directory
        # Create the folder now, so a folder that cannot be used fails here.
        with self._open():
            pass

    @contextmanager
    def _open(self) -> Iterator[Any]:
        from diskcache import Cache

        cache = Cache(self.directory, disk=compressed_disk())
        try:
            yield cache
        finally:
            cache.close()

    def get(self, key: object) -> Any:
        """Return the value kept under ``key``, or ``None``."""
        with self._open() as cache:
            return cache.get(key)

    def set(self, key: object, value: object, expire: float | None = None) -> None:
        """Keep a value under ``key`` until ``expire`` seconds from now."""
        with self._open() as cache:
            cache.set(key, value, expire=expire)

    def clear(self) -> None:
        """Forget everything."""
        with self._open() as cache:
            cache.clear()

    def close(self) -> None:
        """Do nothing: no connection is held between calls. Kept so callers may close anyway."""


class CachedProvider:
    """Answer repeated searches from disk instead of asking the vendor again.

    Each kind of result is kept for its time in ``ttls`` and survives restarts. Failed searches
    are not cached.
    """

    def __init__(
        self,
        provider: MarketDataProvider,
        directory: Path,
        ttls: CacheTtls | None = None,
    ) -> None:
        self._provider = provider
        self._ttls = ttls or CacheTtls()
        self._cache = DiskStore(str(directory))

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
        self._cache.set(key, tuple(instruments), expire=self._ttls.search)
        return instruments

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        """Return the latest figures for many symbols; never cached, as the Screener stores them.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.snapshots(symbols)

    def website(self, symbol: str) -> str:
        """Return the website of a company or fund family; never cached, as the Screener stores it.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.website(symbol)

    def fund_facts(self, symbol: str) -> FundFacts:
        """Return what Yahoo Finance says about a fund itself; never cached, as the Screener stores it.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.fund_facts(symbol)

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        """Return about ``years`` years of daily bars; never cached, as the Screener stores them.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.recent_history(symbol, years)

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
            self._cache.set(key, found, expire=self._ttls.details)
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
            self._cache.set(key, found, expire=self._ttls.profile)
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
            self._cache.set(key, found, expire=self._ttls.fundamentals)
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
            self._cache.set(key, tuple(prices), expire=self._ttls.history)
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
            self._cache.set(key, tuple(articles), expire=self._ttls.news)
        return articles

    def events(self, symbol: str) -> list[MarketEvent]:
        """Return the cached events for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "events", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return list(cached)
        found = self._provider.events(symbol)
        if found:
            self._cache.set(key, tuple(found), expire=self._ttls.events)
        return found

    def dividends(self, symbol: str) -> list[Dividend]:
        """Return the cached dividends for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "dividends", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return list(cached)
        found = self._provider.dividends(symbol)
        if found:
            self._cache.set(key, tuple(found), expire=self._ttls.dividends)
        return found

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        """Return the bars of the given size; never cached, so every call asks the vendor.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.intraday(symbol, interval)

    def quote(self, symbol: str) -> Quote | None:
        """Return the latest price; never cached, so every call asks the vendor.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.quote(symbol)

    def market_open(self, symbol: str) -> bool | None:
        """Return whether the market is open, kept briefly, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        key = (CACHE_VERSION, "market_open", symbol.strip().casefold())
        cached = self._cache.get(key)
        if cached is not None:
            return bool(cached)
        state = self._provider.market_open(symbol)
        if state is not None:
            self._cache.set(key, state, expire=self._ttls.market_open)
        return state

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
            self._cache.set(key, image, expire=self._ttls.icon)
        return image
