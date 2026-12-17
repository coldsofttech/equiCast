"""Searching market data for instruments, whichever vendor supplies it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.market._search._finding import _FindingPart

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.market import (
        CompanyProfile,
        InstrumentDetails,
        IntradaySeries,
        MarketEvent,
        NewsArticle,
        PriceBar,
        Quote,
    )
    from equicast.market._models._fund_holdings import FundHoldings


class MarketSearch(_FindingPart):
    """Find instruments by ticker or name through a market data provider."""

    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return the details of one instrument, or ``None`` if the vendor does not know it.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.details(_check_symbol(symbol))

    def history(self, symbol: str) -> list[PriceBar]:
        """Return every daily bar for a symbol, oldest first; empty if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.history(_check_symbol(symbol))

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        """Return hourly (``1h``, six months) or five-minute (``5m``, 60 days) bars, oldest first.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.intraday(_check_symbol(symbol), interval)

    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the company profile for a symbol, or ``None`` if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.profile(_check_symbol(symbol))

    def news(self, symbol: str, days: int = 30) -> list[NewsArticle]:
        """Return the news from the last ``days`` days for a symbol, newest first.

        Raises:
            ValidationError: If the symbol is empty or too long, or the days are out of range.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from datetime import UTC, datetime, timedelta

        from equicast._config import _catalog as catalog
        from equicast.errors import ValidationError
        from equicast.market._validation import _check_symbol

        symbol = _check_symbol(symbol)
        max_days: int = catalog._section("market_limits", catalog._MARKET)["news_days"]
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
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.events(_check_symbol(symbol))

    def fund_holdings(self, symbol: str) -> FundHoldings | None:
        """Return what an ETF or fund holds, or ``None`` if the vendor does not say.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.fund_holdings(_check_symbol(symbol))

    def quote(self, symbol: str) -> Quote | None:
        """Return the latest price for a symbol, or ``None`` if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.quote(_check_symbol(symbol))

    def market_open(self, symbol: str) -> bool | None:
        """Return whether the symbol's market is open now, or ``None`` if the vendor does not say.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.market_open(_check_symbol(symbol))

    def ex_dividend(self, symbol: str) -> str:
        """Return the declared ex-dividend date as ``YYYY-MM-DD``, or ``""`` if there is none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_symbol

        return self._provider.ex_dividend(_check_symbol(symbol))

    def icon(self, website: str) -> bytes | None:
        """Return the icon image for a company website, or ``None`` if there is none.

        Raises:
            ValidationError: If the website is empty or too long.
            equicast.market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast.market._validation import _check_website

        return self._provider.icon(_check_website(website))

    def remember_isins(self, found: Iterable[ImportInstrument]) -> None:
        """Save the ISIN an import matched to each symbol, where the vendor gave none.

        An ISIN already stored is kept. Nothing is saved when the provider keeps no cache.
        """
        from equicast.market._cache import CachedProvider

        if isinstance(self._provider, CachedProvider):
            self._provider._info._instruments._remember_isins(found)
