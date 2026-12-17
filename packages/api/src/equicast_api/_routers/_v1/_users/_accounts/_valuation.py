"""Values holdings at the latest prices, in the signed-in user's currency."""

from collections.abc import Callable
from typing import Annotated

from equicast import Valuer
from equicast.market import Provider
from fastapi import Depends, Header

from equicast_api._routers._v1._market._common import Guid, Live, Market, live_key
from equicast_api._sessions import CurrentSession


def _quote_of(
    live: Live, market: Market, key: str, minutes: int
) -> Callable[[str], tuple[float, str] | None]:
    from equicast.errors import MarketDataError

    def quote_of(symbol: str) -> tuple[float, str] | None:
        # The stored price when there is one; otherwise ask the vendor once, so a holding that was
        # only just added is priced on the first request instead of the next refresh.
        quote, _ = live.watch(key, symbol, minutes)
        if quote is None:
            try:
                quote = market.quote(symbol)
            except MarketDataError, ValueError:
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
        for symbol in symbols:
            quote, _ = live.watch(key, symbol, minutes)
            if quote is None:
                missing.append(symbol)
            else:
                found[symbol] = (quote.price, quote.currency)
        if missing:
            try:
                priced = _batch(market, missing, QUOTE_BATCH_SIZE)
            except MarketDataError, ValueError:
                return found
            for symbol in missing:
                quote = priced.get(symbol.strip().casefold())
                if quote is not None:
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
    quote_of = _quote_of(live, market, key, session.user.live_refresh_minutes)
    quotes_of = _quotes_of(live, market, key, session.user.live_refresh_minutes)
    return Valuer(quote_of, session.profile.currency(), quotes_of)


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
    minutes = session.user.live_refresh_minutes

    def previous_of(symbol: str) -> float | None:
        quote, _ = live.watch(key, symbol, minutes)
        return None if quote is None else quote.previous_close

    return previous_of


Valued = Annotated[Valuer, Depends(_get_valuer)]
PreviousClose = Annotated[Callable[[str], float | None], Depends(_get_previous)]
