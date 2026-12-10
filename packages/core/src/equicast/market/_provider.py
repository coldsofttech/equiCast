"""The interface every market data vendor implements."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from equicast.market._models import (
        CompanyProfile,
        Dividend,
        FundHoldings,
        Fundamentals,
        FundFacts,
        Instrument,
        InstrumentDetails,
        IntradaySeries,
        MarketEvent,
        NewsArticle,
        PriceBar,
        Quote,
        Snapshot,
    )


class MarketDataProvider(Protocol):
    """A source of market data."""

    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return the details of one instrument, or ``None`` if the vendor does not know it.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments matching a ticker or name, best match first.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        """Return the latest figures for many symbols at once; unknown symbols are left out.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def website(self, symbol: str) -> str:
        """Return the website of a company or fund family, or an empty string if there is none.

        A light lookup for filling the Screener in bulk, so the vendor may answer it faster than
        the other methods; the caller decides how many run at once.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def fund_facts(self, symbol: str) -> FundFacts:
        """Return what the vendor says about an ETF or fund itself; empty if it says nothing.

        A light lookup for filling the Screener in bulk (see ``website``).

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        """Return about ``years`` years and a month of daily bars, oldest first; none if empty.

        A light lookup for filling the Screener in bulk (see ``website``).

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the company profile for a symbol, or ``None`` if the vendor has none.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        """Return the figures the vendor reports for a symbol, or ``None`` if it has none.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def history(self, symbol: str) -> list[PriceBar]:
        """Return every daily bar the vendor has, oldest first; empty if none.

        A bar holds the day's open, high, low, close and volume.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def dividends(self, symbol: str) -> list[Dividend]:
        """Return every dividend or distribution paid per share, oldest first; empty if none.

        Amounts are in the currency the vendor quotes the symbol in.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def ex_dividend(self, symbol: str) -> str:
        """Return the latest declared ex-dividend date as ``YYYY-MM-DD``, or ``""`` if none.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        """Return hourly (``1h``, six months) or five-minute (``5m``, 60 days) bars, oldest first.

        The series also carries the latest day's session.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def news(self, symbol: str) -> list[NewsArticle]:
        """Return the recent news the vendor has for a symbol; empty if none.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def events(self, symbol: str) -> list[MarketEvent]:
        """Return the earnings, analyst rating changes and splits for a symbol, oldest first.

        Earnings the company has yet to report are included with their expected date.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def fund_holdings(self, symbol: str) -> FundHoldings | None:
        """Return what an ETF or fund holds, or ``None`` if the vendor does not say.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def quote(self, symbol: str) -> Quote | None:
        """Return the latest price for a symbol, or ``None`` if the vendor has none.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def market_open(self, symbol: str) -> bool | None:
        """Return whether the symbol's market is open now, or ``None`` if the vendor does not say.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def icon(self, website: str) -> bytes | None:
        """Return the icon image for a company website, or ``None`` if there is none.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        ...
