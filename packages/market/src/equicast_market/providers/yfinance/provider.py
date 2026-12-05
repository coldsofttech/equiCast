"""Yahoo Finance market data provider."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable
    from threading import Lock
    from typing import Any

    from equicast_market import (
        CompanyProfile,
        Dividend,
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

_last_call: float | None = None


@cache
def _yahoo_lock() -> Lock:
    """Return the lock that makes Yahoo requests go one by one.

    Yahoo drops connections when several requests for one page arrive at once.
    """
    import threading

    return threading.Lock()


def _wait_for_slot() -> None:
    """Sleep so that Yahoo requests start at least ``MIN_INTERVAL_SECONDS`` apart."""
    import time

    from equicast_market.config import MIN_INTERVAL_SECONDS

    global _last_call
    if _last_call is not None:
        wait = MIN_INTERVAL_SECONDS - (time.monotonic() - _last_call)
        if wait > 0:
            time.sleep(wait)
    _last_call = time.monotonic()


def _one_at_a_time[T](method: Callable[..., T]) -> Callable[..., T]:
    """Make a provider method wait for other Yahoo Finance requests, throttled and retried.

    Requests start at least a second apart. A failed request is retried with exponential
    backoff and jitter before the error is passed on.
    """
    from functools import wraps

    @wraps(method)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        import random
        import time

        from equicast_market import MarketDataError
        from equicast_market.config import BASE_DELAY_SECONDS, MAX_DELAY_SECONDS, MAX_RETRIES
        from equicast_market.logs import logger

        with _yahoo_lock():
            for attempt in range(MAX_RETRIES + 1):
                _wait_for_slot()
                try:
                    return method(*args, **kwargs)
                except MarketDataError as exc:
                    target = next((a for a in args[1:] if isinstance(a, str)), "-")
                    if attempt == MAX_RETRIES:
                        logger.exception(
                            "%s failed for %s, retries exhausted", method.__name__, target
                        )
                        raise
                    logger.warning(
                        "%s failed for %s (try %d of %d): %s",
                        method.__name__,
                        target,
                        attempt + 1,
                        MAX_RETRIES + 1,
                        exc,
                    )
                    delay = min(MAX_DELAY_SECONDS, BASE_DELAY_SECONDS * 2**attempt)
                    time.sleep(delay * random.uniform(0.5, 1.0))  # noqa: S311
        raise AssertionError("unreachable")  # pragma: no cover

    return wrapper


class YahooProvider:
    """Market data from Yahoo Finance."""

    @_one_at_a_time
    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments Yahoo Finance matches to a ticker or name.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.search import search_instruments

        return search_instruments(query, limit)

    @_one_at_a_time
    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        """Return the latest figures Yahoo Finance has for many symbols in one request.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.snapshots import load_snapshots

        return load_snapshots(symbols)

    def website(self, symbol: str) -> str:
        """Return the website of a company or fund family, or an empty string if there is none.

        Not held to one request at a time, so the Screener can fetch many at once.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.bulk import load_website

        return load_website(symbol)

    def fund_facts(self, symbol: str) -> FundFacts:
        """Return what Yahoo Finance says about a fund itself; empty if it says nothing.

        Not held to one request at a time, so the Screener can fetch many at once.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.bulk import load_fund_facts

        return load_fund_facts(symbol)

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        """Return about ``years`` years and a month of daily bars, oldest first; none if empty.

        Not held to one request at a time, so the Screener can fetch many at once.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.bulk import load_recent_history

        return load_recent_history(symbol, years)

    @_one_at_a_time
    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return what Yahoo Finance has on record for a symbol, or ``None`` if it has nothing.

        The tax domicile is the country in the ISIN's first two letters.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.details import load_details

        return load_details(symbol)

    @_one_at_a_time
    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the company profile Yahoo Finance has for a symbol, or ``None`` if none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.profile import load_profile

        return load_profile(symbol)

    @_one_at_a_time
    def fundamentals(self, symbol: str) -> Fundamentals | None:
        """Return the figures Yahoo Finance reports for a symbol, or ``None`` if it has none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.fundamentals import load_fundamentals

        return load_fundamentals(symbol)

    @_one_at_a_time
    def history(self, symbol: str) -> list[PriceBar]:
        """Return every daily bar Yahoo Finance has for a symbol, oldest first.

        Prices are adjusted for splits and dividends, so growth includes reinvested income.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.history import load_history

        return load_history(symbol)

    @_one_at_a_time
    def dividends(self, symbol: str) -> list[Dividend]:
        """Return every dividend Yahoo Finance has for a symbol, oldest first.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.dividends import load_dividends

        return load_dividends(symbol)

    @_one_at_a_time
    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        """Return the hourly (six months) or ``5m`` (60 days) bars Yahoo Finance has, oldest first.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.intraday import load_intraday

        return load_intraday(symbol, interval)

    @_one_at_a_time
    def news(self, symbol: str) -> list[NewsArticle]:
        """Return the recent news Yahoo Finance has for a symbol, in the order Yahoo gives it.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.news import load_news

        return load_news(symbol)

    @_one_at_a_time
    def events(self, symbol: str) -> list[MarketEvent]:
        """Return the earnings, rating changes and splits Yahoo Finance has, oldest first.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.events import load_events

        return load_events(symbol)

    @_one_at_a_time
    def quote(self, symbol: str) -> Quote | None:
        """Return the latest price Yahoo Finance has for a symbol, or ``None`` if none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.quote import load_quote

        return load_quote(symbol)

    @_one_at_a_time
    def market_open(self, symbol: str) -> bool | None:
        """Return whether the regular session is open on Yahoo Finance, or ``None`` if unknown.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance.market_state import load_market_open

        return load_market_open(symbol)

    def icon(self, website: str) -> bytes | None:
        """Return the icon for a company website, or ``None`` if there is none.

        Raises:
            MarketDataError: If the icon service cannot be reached.
        """
        from equicast_market.icons import fetch_favicon

        return fetch_favicon(website)
