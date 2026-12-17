"""Finds instruments."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

from equicast._config import _catalog as catalog
from equicast.market._analytics import _AnalyticsMixin

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.market import (
        FundFacts,
        Instrument,
        MarketDataProvider,
        PriceBar,
        Snapshot,
    )
    from equicast.market.providers import Provider
    from equicast.screener import ScreenerStore


_SEARCH_LIMIT: int = catalog._section("market_defaults", catalog._MARKET)["search_results"]


class _FindingPart(_AnalyticsMixin):
    """Finds instruments."""

    def __init__(self, provider: MarketDataProvider, local: ScreenerStore | None = None) -> None:
        self._provider = provider
        self._local = local

    @classmethod
    def for_provider(
        cls, provider: Provider, cache_directory: Path, local: ScreenerStore | None = None
    ) -> Self:
        """Return a search over the named vendor, with its answers cached in the market database in a directory.

        With a local store, a search the vendor cannot answer is answered from it.

        Raises:
            ImportError: If the vendor's extra is not installed.
        """
        from equicast._config import _catalog as catalog
        from equicast.market._settings import CacheTtls
        from equicast.market.providers import create_provider

        ttls = CacheTtls(**catalog._section("market_ttl_seconds", catalog._MARKET))
        return cls(create_provider(provider, cache_directory, ttls), local)

    def clear_cache(self) -> None:
        """Forget the cached answers and the Screener's data, so both are downloaded again."""
        from equicast._logs import _logger
        from equicast.market._cache import CachedProvider

        _logger.info("clearing the market cache and the Screener's data")
        if isinstance(self._provider, CachedProvider):
            self._provider.clear()
        if self._local is not None:
            self._local.clear()

    def quick_search(self, query: str, limit: int = 5) -> list[Instrument]:
        """Search for many queries at once, such as the ISINs of an import.

        Safe to call from several threads. Instruments come without a website.

        Raises:
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._quick import _quick_search

        return _quick_search(self._provider, query.strip(), limit)

    def search(self, query: str, limit: int = _SEARCH_LIMIT) -> list[Instrument]:
        """Return the instruments matching a ticker or name, best match first.

        Raises:
            ValidationError: If the query is empty or too long, or the limit is out of range.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast._config import _catalog as catalog
        from equicast.errors import MarketDataError, ValidationError
        from equicast.market import Instrument

        limits = catalog._section("market_limits", catalog._MARKET)
        query = query.strip()
        if not query:
            raise ValidationError("query must not be empty")
        if len(query) > limits["query_length"]:
            raise ValidationError(f"query must be at most {limits['query_length']} characters")
        if not 1 <= limit <= limits["results"]:
            raise ValidationError(f"limit must be between 1 and {limits['results']}")
        failure: MarketDataError | None = None
        try:
            found = self._provider.search(query, limit)
        except MarketDataError as exc:
            found, failure = [], exc
        if not found and self._local is not None:
            type_names = catalog._section("instrument_type_names", catalog._MARKET)
            found = [
                Instrument(
                    symbol=row.symbol,
                    name=row.name,
                    exchange=row.exchange,
                    instrument_type=type_names.get(row.instrument_type, row.instrument_type),
                )
                for row in self._local.search(query, limit)
            ]
        if not found and failure is not None:
            raise failure
        return found

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        """Return the latest figures for many symbols at once; unknown symbols are left out.

        Raises:
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.snapshots(symbols)

    def lookup_website(self, symbol: str) -> str:
        """Return the website of a company or fund family, or an empty string if there is none.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.website(_check_symbol(symbol))

    def lookup_fund_facts(self, symbol: str) -> FundFacts:
        """Return the family, category, yearly cost and launch date of a fund; empty if unknown.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.fund_facts(_check_symbol(symbol))

    def lookup_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        """Return about ``years`` years of daily bars for a symbol, oldest first; none if empty.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.recent_history(_check_symbol(symbol), years)
