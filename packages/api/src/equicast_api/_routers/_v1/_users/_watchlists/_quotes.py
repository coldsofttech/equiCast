"""The latest figures of everything in a watchlist."""

from dataclasses import asdict
from typing import TYPE_CHECKING, Annotated, Any

from equicast.market import Provider
from fastapi import Header, HTTPException, status

from equicast_api._routers._v1._market._common import (
    Guid,
    Live,
    Market,
    Store,
    Sync,
    icon_url,
    live_key,
)
from equicast_api._routers._v1._users._accounts._valuation import _quote_of
from equicast_api._routers._v1._users._watchlists._common import (
    _ERRORS,
    WatchlistId,
    _mapped,
    _new_router,
)
from equicast_api._schemas._v1._users._watchlists import WatchlistQuoteResponse
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from equicast.watchlists import WatchlistQuote

_router = _new_router()

_QUOTE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_ERRORS,
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@_router.get("/{watchlist_id}/quotes", summary="Get a watchlist's figures", responses=_QUOTE_ERRORS)
def watchlist_figures(
    watchlist_id: WatchlistId,
    session: CurrentSession,
    market: Market,
    live: Live,
    store: Store,
    sync: Sync,
    guid: Guid,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> list[WatchlistQuoteResponse]:
    """Return the latest figures of each symbol, priced in one request to the vendor.

    A symbol whose chart is not downloaded yet is marked ``history_pending``, and its download
    is started; ask again for its changes, trend and 52-week range.
    """
    from equicast.errors import MarketDataError
    from equicast.watchlists import watchlist_quotes

    with _mapped():
        items = session.watchlists.items(watchlist_id)
    symbols = [item.symbol for item in items]
    added = {
        item.symbol: (item.added_price, item.added_currency)
        for item in items
        if item.added_price is not None and item.added_currency
    }
    key = live_key(guid, x_market_provider)
    try:
        quotes = watchlist_quotes(
            symbols,
            snapshots=market.snapshots,
            rows=store.rows_for(symbols),
            rate_of=_quote_of(live, market, key, session.user.live_refresh_minutes),
            currency=session.profile.currency(),
            added=added,
        )
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    sync.look_up([quote.symbol for quote in quotes if quote.history_pending])
    return [_quote_response(quote) for quote in quotes]


def _quote_response(quote: WatchlistQuote) -> WatchlistQuoteResponse:
    fields = asdict(quote)
    website = fields.pop("website")
    return WatchlistQuoteResponse(**fields, icon_url=icon_url(website))
