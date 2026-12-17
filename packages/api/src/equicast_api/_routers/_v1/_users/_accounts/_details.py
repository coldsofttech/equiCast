"""Looking up what a holding saved without a name is called, and where it trades."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market import MarketSearch


def _vendor_describe(market: MarketSearch) -> Callable[[str], tuple[str, str, str, str] | None]:
    """Return a lookup of a ticker's ``(name, exchange, type, website)`` through the market."""

    def describe(ticker: str) -> tuple[str, str, str, str] | None:
        found = market.details(ticker)
        if found is None:
            return None
        return found.name, found.exchange, found.quote_type, found.website

    return describe
