"""Yahoo Finance market data provider."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.market.providers.yfinance._pacing import (
    _for_history,
    _in_background,
    _one_at_a_time,
)
from equicast.market.providers.yfinance._screener import _ScreenerLookups

if TYPE_CHECKING:
    from equicast.market import (
        CompanyProfile,
        Dividend,
        Fundamentals,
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


class _YahooProvider(_ScreenerLookups):
    """Market data from Yahoo Finance."""

    @_one_at_a_time
    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments Yahoo Finance matches to a ticker or name.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._search import _search_instruments

        return _search_instruments(query, limit)

    @_in_background
    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        """Return the latest figures Yahoo Finance has for many symbols in one request.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance.snapshots import _load_snapshots

        return _load_snapshots(symbols)

    @_one_at_a_time
    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return what Yahoo Finance has on record for a symbol, or ``None`` if it has nothing.

        The tax domicile is the country in the ISIN's first two letters.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._details import _load_details

        return _load_details(symbol)

    @_one_at_a_time
    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the company profile Yahoo Finance has for a symbol, or ``None`` if none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._profile import _load_profile

        return _load_profile(symbol)

    @_one_at_a_time
    def fundamentals(self, symbol: str) -> Fundamentals | None:
        """Return the figures Yahoo Finance reports for a symbol, or ``None`` if it has none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._fundamentals import _load_fundamentals

        return _load_fundamentals(symbol)

    @_for_history
    def history(self, symbol: str) -> list[PriceBar]:
        """Return every daily bar Yahoo Finance has for a symbol, oldest first.

        Prices are adjusted for splits and dividends, so growth includes reinvested income.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._history import _load_history

        return _load_history(symbol)

    @_one_at_a_time
    def dividends(self, symbol: str) -> list[Dividend]:
        """Return every dividend Yahoo Finance has for a symbol, oldest first.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._dividends import _load_dividends

        return _load_dividends(symbol)

    @_one_at_a_time
    def fund_holdings(self, symbol: str) -> FundHoldings | None:
        """Return what Yahoo Finance says a fund holds, or ``None`` if it says nothing.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._holdings import _load_fund_holdings

        return _load_fund_holdings(symbol)

    @_one_at_a_time
    def ex_dividend(self, symbol: str) -> str:
        """Return the latest declared ex-dividend date as ``YYYY-MM-DD``, or ``""`` if none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._ex_dividend import _load_ex_dividend

        return _load_ex_dividend(symbol)

    @_for_history
    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        """Return the hourly (six months) or ``5m`` (60 days) bars Yahoo Finance has, oldest first.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._intraday import _load_intraday

        return _load_intraday(symbol, interval)

    @_one_at_a_time
    def news(self, symbol: str) -> list[NewsArticle]:
        """Return the recent news Yahoo Finance has for a symbol, in the order Yahoo gives it.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._news import _load_news

        return _load_news(symbol)

    @_one_at_a_time
    def events(self, symbol: str) -> list[MarketEvent]:
        """Return the earnings, rating changes and splits Yahoo Finance has, oldest first.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._events import _load_events

        return _load_events(symbol)

    @_in_background
    def quote(self, symbol: str) -> Quote | None:
        """Return the latest price Yahoo Finance has for a symbol, or ``None`` if none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._quote import _load_quote

        return _load_quote(symbol)

    @_one_at_a_time
    def market_open(self, symbol: str) -> bool | None:
        """Return whether the regular session is open on Yahoo Finance, or ``None`` if unknown.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast.market.providers.yfinance._market_state import _load_market_open

        return _load_market_open(symbol)

    def icon(self, website: str) -> bytes | None:
        """Return the icon for a company website, or ``None`` if there is none.

        Raises:
            MarketDataError: If the icon service cannot be reached.
        """
        from equicast.market._icons import _fetch_favicon

        return _fetch_favicon(website)
