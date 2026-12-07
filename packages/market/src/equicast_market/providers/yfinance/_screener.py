"""The light Yahoo Finance lookups the Screener runs many at a time."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast_market._models import FundFacts, PriceBar


class _ScreenerLookups:
    """Lookups the Screener can run many at a time, as they skip the one-request-at-a-time lock."""

    def website(self, symbol: str) -> str:
        """Return the website of a company or fund family, or an empty string if there is none.

        Not held to one request at a time, so the Screener can fetch many at once.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance._bulk import _load_website

        return _load_website(symbol)

    def fund_facts(self, symbol: str) -> FundFacts:
        """Return what Yahoo Finance says about a fund itself; empty if it says nothing.

        Not held to one request at a time, so the Screener can fetch many at once.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance._bulk import _load_fund_facts

        return _load_fund_facts(symbol)

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        """Return about ``years`` years and a month of daily bars, oldest first; none if empty.

        Not held to one request at a time, so the Screener can fetch many at once.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        from equicast_market.providers.yfinance._bulk import _load_recent_history

        return _load_recent_history(symbol, years)
