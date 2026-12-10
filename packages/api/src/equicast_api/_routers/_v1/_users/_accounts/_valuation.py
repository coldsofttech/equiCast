"""Values holdings at the latest prices, in the signed-in user's currency."""

from typing import TYPE_CHECKING, Annotated

from equicast import Valuer
from equicast.market import Provider
from fastapi import Depends, Header

from equicast_api._routers._v1._market._common import Guid, Live, Market, live_key
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from collections.abc import Callable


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
    return Valuer(quote_of, session.profile.currency())


Valued = Annotated[Valuer, Depends(_get_valuer)]
