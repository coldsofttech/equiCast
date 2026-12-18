"""A cache in the market database around any market data provider."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.market._cache._lookup import _CachedLookups
from equicast.market._cache._shared import _SharedStore
from equicast.market._cache._store import _DbStore
from equicast.market._info import _InfoStore
from equicast.market._settings import CacheTtls

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.market._models import (
        CompanyProfile,
        Dividend,
        Fundamentals,
        FundFacts,
        FundHoldings,
        Instrument,
        InstrumentDetails,
        IntradaySeries,
        MarketEvent,
        NewsArticle,
        PriceBar,
        Quote,
        Snapshot,
    )
    from equicast.market._provider import MarketDataProvider


class CachedProvider(_CachedLookups):
    """Answer repeated searches from the market database instead of asking the vendor again.

    Each kind of result is kept for its time in ``ttls`` and survives restarts. Failed searches
    are not cached.
    """

    def __init__(
        self, provider: MarketDataProvider, directory: Path, ttls: CacheTtls | None = None
    ) -> None:
        self._provider = provider
        self._ttls = ttls or CacheTtls()
        self._cache = _DbStore(directory)
        self._info = _InfoStore(self._cache._database, self._ttls)
        self._shared = _SharedStore(self._cache._database)

    def clear(self) -> None:
        """Forget everything cached, so the next lookups ask the vendor again."""
        self._cache._clear()
        self._info._clear()

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the cached instruments for this search, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._lookup_list(
            "search", query, lambda: self._provider.search(query, limit), limit, keep_empty=True
        )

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
        """Return what Yahoo Finance says about a fund itself; never cached.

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
        return self._info._details(symbol, lambda: self._provider.details(symbol))

    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the cached profile for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._info._profile(symbol, lambda: self._provider.profile(symbol))

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        """Return the cached figures for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._lookup("fundamentals", symbol, lambda: self._provider.fundamentals(symbol))

    def history(self, symbol: str) -> list[PriceBar]:
        """Return the daily bars the market sync stored, asking the vendor only if none are.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._shared.history(symbol, lambda: self._provider.history(symbol))

    def news(self, symbol: str) -> list[NewsArticle]:
        """Return the news the market sync stored, asking the vendor only if none is.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._shared.listing("news", symbol, lambda: self._provider.news(symbol))

    def events(self, symbol: str) -> list[MarketEvent]:
        """Return the events the market sync stored, asking the vendor only if none are.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._shared.listing("events", symbol, lambda: self._provider.events(symbol))

    def dividends(self, symbol: str) -> list[Dividend]:
        """Return the dividends the market sync stored, asking the vendor only if none are.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._shared.listing("dividends", symbol, lambda: self._provider.dividends(symbol))

    def ex_dividend(self, symbol: str) -> str:
        """Return the cached ex-dividend date for this symbol, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        # "No date" is an answer too, and is kept.
        return self._lookup("ex_dividend", symbol, lambda: self._provider.ex_dividend(symbol)) or ""

    def fund_holdings(self, symbol: str) -> FundHoldings | None:
        """Return the holdings the market sync stored, asking the vendor only if none are.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._shared.fund_holdings(symbol, lambda: self._provider.fund_holdings(symbol))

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
        """Return whether the market is open, from the market sync's recent answer.

        Raises:
            MarketDataError: If the vendor is asked and cannot be reached.
        """
        return self._shared.market_open(symbol, lambda: self._provider.market_open(symbol))

    def icon(self, website: str) -> bytes | None:
        """Return the cached icon of this website's domain, asking the vendor on a miss.

        Raises:
            MarketDataError: If the vendor is asked, cannot be reached and nothing is kept.
        """
        return self._info._icon(website, lambda: self._provider.icon(website))
