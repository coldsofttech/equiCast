"""Prices many symbols with one vendor request, as quotes the live cache can keep."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market import MarketSearch, Provider, Quote, Snapshot

    from equicast_api._live import LiveQuotes


def _quote_of(snapshot: Snapshot) -> Quote | None:
    """Return the snapshot as a quote, or ``None`` if the vendor gave no price."""
    from equicast.market import Quote

    price = snapshot.price
    if price is None:
        return None
    percent = snapshot.change_percent
    previous = price / (1 + percent / 100) if percent is not None and percent > -100 else None
    return Quote(price=price, previous_close=previous, currency=snapshot.currency)


def _quotes_of(market: MarketSearch, symbols: list[str], size: int) -> dict[str, Quote]:
    """Return a quote for each symbol the vendor prices, keyed by the symbol in lower case.

    Asks for ``size`` symbols at a time. A batch that fails is left out, so its symbols stay
    unpriced for now.

    Raises:
        equicast.market.MarketDataError: If every batch failed.
    """
    from equicast.errors import MarketDataError

    found: dict[str, Quote] = {}
    failure: MarketDataError | None = None
    for start in range(0, len(symbols), size):
        try:
            snapshots = market.snapshots(symbols[start : start + size])
        except MarketDataError as exc:
            failure = exc
            continue
        for snapshot in snapshots:
            quote = _quote_of(snapshot)
            if quote is not None:
                found[snapshot.symbol.casefold()] = quote
    if failure is not None and not found:
        raise failure
    return found


def _live_quotes(market_of: Callable[[str, Provider], MarketSearch]) -> LiveQuotes:
    """Return a refresher that prices one symbol at a time, or a provider's due symbols in batches.

    Its provider keys are ``"<user guid>|<provider>"``, as the valuation builds them.
    """
    from equicast import QUOTE_BATCH_SIZE
    from equicast.market import Provider

    from equicast_api._live import LiveQuotes

    def fetch(key: str, symbol: str) -> Quote | None:
        guid, provider = key.split("|")
        return market_of(guid, Provider(provider)).quote(symbol)

    def fetch_many(key: str, symbols: list[str]) -> dict[str, Quote]:
        guid, provider = key.split("|")
        return _quotes_of(market_of(guid, Provider(provider)), symbols, QUOTE_BATCH_SIZE)

    return LiveQuotes(fetch, fetch_many)
