"""Searching market data for instruments, whichever vendor supplies it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

from equicast.market.analytics import AnalyticsMixin
from equicast.market.validation import check_symbol, check_website

if TYPE_CHECKING:
    from pathlib import Path

    from equicast_market import (
        CompanyProfile,
        FundFacts,
        Instrument,
        InstrumentDetails,
        IntradaySeries,
        MarketDataProvider,
        MarketEvent,
        NewsArticle,
        PriceBar,
        Quote,
        Snapshot,
    )
    from equicast_market.providers import Provider
    from equicast_screener.store import ScreenerStore


class MarketSearch(AnalyticsMixin):
    """Find instruments by ticker or name through a market data provider."""

    def __init__(self, provider: MarketDataProvider, local: ScreenerStore | None = None) -> None:
        self._provider = provider
        self._local = local

    @classmethod
    def for_provider(
        cls, provider: Provider, cache_directory: Path, local: ScreenerStore | None = None
    ) -> Self:
        """Return a search over the named vendor, with its answers cached under a directory.

        With a local store, a search the vendor cannot answer is answered from it.

        Raises:
            ImportError: If the vendor's extra is not installed.
        """
        from equicast_market.config import CacheTtls
        from equicast_market.providers import create_provider

        from equicast.config import catalog

        ttls = CacheTtls(**catalog.section("market_ttl_seconds", catalog.MARKET))
        return cls(create_provider(provider, cache_directory, ttls), local)

    def clear_cache(self) -> None:
        """Forget the cached answers and the Screener's data, so both are downloaded again."""
        from equicast_market.cache import CachedProvider

        from equicast.logs import logger

        logger.info("clearing the market cache and the Screener's data")
        if isinstance(self._provider, CachedProvider):
            self._provider.clear()
        if self._local is not None:
            self._local.clear()

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments matching a ticker or name, best match first.

        Raises:
            ValidationError: If the query is empty or too long, or the limit is out of range.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast_market import Instrument, MarketDataError

        from equicast.config import catalog
        from equicast.errors import ValidationError

        limits = catalog.section("market_limits", catalog.MARKET)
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
            type_names = catalog.section("instrument_type_names", catalog.MARKET)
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
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.snapshots(symbols)

    def lookup_website(self, symbol: str) -> str:
        """Return the website of a company or fund family, or an empty string if there is none.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.website(check_symbol(symbol))

    def lookup_fund_facts(self, symbol: str) -> FundFacts:
        """Return the family, category, yearly cost and launch date of a fund; empty if unknown.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.fund_facts(check_symbol(symbol))

    def lookup_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        """Return about ``years`` years of daily bars for a symbol, oldest first; none if empty.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.recent_history(check_symbol(symbol), years)

    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return the details of one instrument, or ``None`` if the vendor does not know it.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.details(check_symbol(symbol))

    def history(self, symbol: str) -> list[PriceBar]:
        """Return every daily bar for a symbol, oldest first; empty if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.history(check_symbol(symbol))

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        """Return hourly (``1h``, six months) or five-minute (``5m``, 60 days) bars, oldest first.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.intraday(check_symbol(symbol), interval)

    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the company profile for a symbol, or ``None`` if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.profile(check_symbol(symbol))

    def news(self, symbol: str, days: int = 30) -> list[NewsArticle]:
        """Return the news from the last ``days`` days for a symbol, newest first.

        Raises:
            ValidationError: If the symbol is empty or too long, or the days are out of range.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        from datetime import UTC, datetime, timedelta

        from equicast.config import catalog
        from equicast.errors import ValidationError

        symbol = check_symbol(symbol)
        max_days: int = catalog.section("market_limits", catalog.MARKET)["news_days"]
        if not 1 <= days <= max_days:
            raise ValidationError(f"days must be between 1 and {max_days}")
        since = datetime.now(UTC) - timedelta(days=days)
        recent = [
            article
            for article in self._provider.news(symbol)
            if article.published.astimezone(UTC) >= since
        ]
        return sorted(recent, key=lambda article: article.published, reverse=True)

    def events(self, symbol: str) -> list[MarketEvent]:
        """Return the earnings, analyst rating changes and splits for a symbol, oldest first.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.events(check_symbol(symbol))

    def quote(self, symbol: str) -> Quote | None:
        """Return the latest price for a symbol, or ``None`` if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.quote(check_symbol(symbol))

    def market_open(self, symbol: str) -> bool | None:
        """Return whether the symbol's market is open now, or ``None`` if the vendor does not say.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.market_open(check_symbol(symbol))

    def icon(self, website: str) -> bytes | None:
        """Return the icon image for a company website, or ``None`` if there is none.

        Raises:
            ValidationError: If the website is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.icon(check_website(website))
