"""The lists equiCast makes from what it already knows; they are read, never stored."""

from typing import Annotated

from equicast.market import Provider
from fastapi import Header, HTTPException, Query

from equicast_api import _market_sync
from equicast_api._routers._v1._market._common import Guid, Live, Market, Store, Sync, live_key
from equicast_api._routers._v1._users._accounts._valuation import _quote_of
from equicast_api._routers._v1._users._watchlists._builtin_lists import (
    BuiltInKey,
    Period,
    _built_in,
    _locked,
    _member_count,
    _Sources,
)
from equicast_api._routers._v1._users._watchlists._common import _new_router
from equicast_api._routers._v1._users._watchlists._quotes import _QUOTE_ERRORS, _quote_response
from equicast_api._schemas._v1._users._watchlists import (
    BuiltInResponse,
    WatchlistQuoteResponse,
)
from equicast_api._sessions import CurrentSession

_router = _new_router()


@_router.get("/built-in", summary="List the built-in watchlists")
def list_built_in(session: CurrentSession) -> list[BuiltInResponse]:
    """Return the built-in lists in order.

    ``item_count`` is given where it is known without working the list out; the count endpoint
    gives the rest. ``pro_locked`` marks a Pro list that no licensed add-on supplies.
    """
    from equicast.watchlists import builtin_limit, market_symbols

    held = len(session.watchlists.holdings())
    counts = {"holdings": held, "movers": held, "markets": len(market_symbols())}
    return [
        BuiltInResponse(
            key=key, item_count=counts.get(key), limit=builtin_limit(key), pro_locked=_locked(key)
        )
        for key in BuiltInKey
    ]


@_router.get("/built-in/{key}/count", summary="Count a built-in list's members")
def count_built_in(
    key: BuiltInKey, session: CurrentSession, market: Market, store: Store, sync: Sync
) -> BuiltInResponse:
    """Return how many securities a built-in list holds, without pricing them.

    Winners and losers are counted over the day. A locked Pro list has no count.
    """
    from equicast.watchlists import builtin_limit

    if _locked(key):
        return BuiltInResponse(key=key, item_count=None, limit=builtin_limit(key), pro_locked=True)

    # Counting prices nothing, so there is no rate to give.
    sources = _Sources(session, market, store, sync, rate_of=lambda *_: None)
    return BuiltInResponse(
        key=key, item_count=_member_count(key, sources), limit=builtin_limit(key)
    )


@_router.get(
    "/built-in/{key}/quotes",
    summary="Get a built-in list's figures",
    responses={**_QUOTE_ERRORS, 403: {"description": "The list is Pro and locked."}},
)
def built_in_figures(
    key: BuiltInKey,
    session: CurrentSession,
    market: Market,
    live: Live,
    store: Store,
    sync: Sync,
    guid: Guid,
    period: Annotated[
        Period, Query(description="What winners, losers and movers are ranked over.")
    ] = Period.DAY,
    account_id: Annotated[
        int | None, Query(ge=1, description="Only this account's holdings, for movers.")
    ] = None,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> list[WatchlistQuoteResponse]:
    """Return the latest figures of a built-in list's members, in the list's order.

    Winners, losers, the year's high and low and the yields are chosen on the figures of the last
    Screener refresh. A symbol whose chart is not downloaded yet is marked ``history_pending``.
    ``ex-dividend`` is Pro: without a licensed add-on it is refused.
    """
    if _locked(key):
        raise HTTPException(403, "This list is available with Pro.")
    rate_of = _quote_of(
        live,
        market,
        live_key(guid, x_market_provider),
        _market_sync.refresh_minutes() or session.user.live_refresh_minutes,
    )
    sources = _Sources(session, market, store, sync, rate_of)
    return [_quote_response(quote) for quote in _built_in(key, sources, period, account_id)]
