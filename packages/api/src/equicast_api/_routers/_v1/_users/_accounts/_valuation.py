"""Values holdings at the latest prices, in the signed-in user's currency."""

from collections.abc import Callable
from typing import Annotated

from equicast import Valuer
from equicast.market import Provider
from fastapi import Depends, Header

from equicast_api import _market_sync
from equicast_api._routers._v1._market._common import Guid, Live, Market, live_key
from equicast_api._sessions import CurrentSession


def _minutes(session: CurrentSession) -> int:
    """Return how often prices refresh: the shared interval, or the user's own if it is unknown."""
    return _market_sync.refresh_minutes() or session.user.live_refresh_minutes


def _stored(symbol: str) -> tuple[float, str] | None:
    """Return the price in the market database, which is read before anything else."""
    found = _market_sync.stored_quotes([symbol]).get(symbol.upper())
    return None if found is None else (found[0].price, found[0].currency)


def _quote_of(
    live: Live, market: Market, key: str, minutes: int
) -> Callable[[str], tuple[float, str] | None]:
    from equicast.errors import MarketDataError

    def quote_of(symbol: str) -> tuple[float, str] | None:
        if (known := _stored(symbol)) is not None:
            return known
        # The stored price when there is one; otherwise ask the vendor once, so a holding that was
        # only just added is priced on the first request instead of the next refresh.
        quote, _ = live.watch(key, symbol, minutes)
        if quote is None:
            # A symbol the market just failed to price is left alone for a while, not asked again.
            if live.cooling(key, symbol):
                return None
            try:
                quote = market.quote(symbol)
            except MarketDataError, ValueError:
                live.miss(key, symbol)
                return None
        return None if quote is None else (quote.price, quote.currency)

    return quote_of


def _quotes_of(
    live: Live, market: Market, key: str, minutes: int
) -> Callable[[list[str]], dict[str, tuple[float, str] | None]]:
    from equicast import QUOTE_BATCH_SIZE
    from equicast.errors import MarketDataError

    from equicast_api._routers._v1._market._batch_quotes import _quotes_of as _batch

    def quotes_of(symbols: list[str]) -> dict[str, tuple[float, str] | None]:
        # What the background refresh stored; the rest is priced in one request (per batch), so
        # a page never waits for one price lookup per symbol.
        found: dict[str, tuple[float, str] | None] = {}
        missing: list[str] = []
        known = _market_sync.stored_quotes(symbols)
        for symbol in symbols:
            if (hit := known.get(symbol.upper())) is not None:
                found[symbol] = (hit[0].price, hit[0].currency)
                continue
            quote, _ = live.watch(key, symbol, minutes)
            if quote is None:
                if not live.cooling(key, symbol):
                    missing.append(symbol)
            else:
                found[symbol] = (quote.price, quote.currency)
        if missing:
            try:
                priced = _batch(market, missing, QUOTE_BATCH_SIZE)
            except MarketDataError, ValueError:
                priced = {}
            for symbol in missing:
                quote = priced.get(symbol.strip().casefold())
                if quote is None:
                    live.miss(key, symbol)
                else:
                    live.store(key, symbol, quote)
                    found[symbol] = (quote.price, quote.currency)
        return found

    return quotes_of


def _get_valuer(
    session: CurrentSession,
    live: Live,
    market: Market,
    guid: Guid,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> Valuer:
    """Return a valuer for the signed-in user, using the prices kept fresh in the background."""
    key = live_key(guid, x_market_provider)
    quote_of = _quote_of(live, market, key, _minutes(session))
    quotes_of = _quotes_of(live, market, key, _minutes(session))
    return Valuer(quote_of, session.profile.currency(), quotes_of)


def _get_stored_valuer(
    session: CurrentSession,
    live: Live,
    guid: Guid,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> Valuer:
    """Return a valuer that only reads the prices stored so far, so it never waits on the vendor.

    A symbol it has no price for is valued at cost; asking about it also queues it for the
    background refresh, so a later request finds the price.
    """
    key = live_key(guid, x_market_provider)
    minutes = _minutes(session)

    def stored(symbol: str) -> tuple[float, str] | None:
        if (known := _stored(symbol)) is not None:
            return known
        quote, _ = live.watch(key, symbol, minutes)
        return None if quote is None else (quote.price, quote.currency)

    def stored_many(symbols: list[str]) -> dict[str, tuple[float, str] | None]:
        # One database read for the whole list, not one per symbol.
        known = _market_sync.stored_quotes(symbols)
        found: dict[str, tuple[float, str] | None] = {}
        for symbol in symbols:
            if (hit := known.get(symbol.upper())) is not None:
                found[symbol] = (hit[0].price, hit[0].currency)
            else:
                quote, _ = live.watch(key, symbol, minutes)
                found[symbol] = None if quote is None else (quote.price, quote.currency)
        return found

    return Valuer(stored, session.profile.currency(), stored_many)


def _get_previous(
    session: CurrentSession,
    live: Live,
    guid: Guid,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> Callable[[str], float | None]:
    """Return a lookup of a symbol previous close, from the quotes kept fresh in the background."""
    key = live_key(guid, x_market_provider)
    minutes = _minutes(session)

    def previous_of(symbol: str) -> float | None:
        if (hit := _market_sync.stored_quotes([symbol]).get(symbol.upper())) is not None:
            return hit[0].previous_close
        quote, _ = live.watch(key, symbol, minutes)
        return None if quote is None else quote.previous_close

    return previous_of


Valued = Annotated[Valuer, Depends(_get_valuer)]
StoredValued = Annotated[Valuer, Depends(_get_stored_valuer)]
PreviousClose = Annotated[Callable[[str], float | None], Depends(_get_previous)]
