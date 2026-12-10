"""Adding, listing, editing, ordering and moving the symbols of watchlists."""

from dataclasses import asdict
from typing import Annotated

from fastapi import Path

from equicast_api._routers._v1._market._common import Market, Sync
from equicast_api._routers._v1._users._watchlists._common import (
    _ERRORS,
    WatchlistId,
    _mapped,
    _new_router,
)
from equicast_api._routers._v1._users._watchlists._prices import _added_prices
from equicast_api._schemas._v1._users._watchlists import (
    ItemResponse,
    ItemsAdd,
    ItemsSend,
    NoteChange,
    SkippedResponse,
    SymbolList,
)
from equicast_api._sessions import CurrentSession

_router = _new_router()


@_router.post("/items", summary="Add symbols to watchlists", responses=_ERRORS)
def add_items(
    body: ItemsAdd, session: CurrentSession, market: Market, sync: Sync
) -> list[SkippedResponse]:
    """Add symbols, keeping the price each has now, and start downloading their charts."""
    price_of = _added_prices(market, body.symbols)
    with _mapped():
        skipped = session.watchlists.add_items(body.symbols, body.watchlist_ids, price_of)
    sync.look_up([symbol.strip().upper() for symbol in body.symbols])
    return [SkippedResponse(watchlist_id=i, symbols=s) for i, s in skipped.items()]


@_router.get("/{watchlist_id}/items", summary="List a watchlist's symbols", responses=_ERRORS)
def list_items(watchlist_id: WatchlistId, session: CurrentSession) -> list[ItemResponse]:
    """Return the watchlist's symbols in order."""
    with _mapped():
        return [ItemResponse(**asdict(item)) for item in session.watchlists.items(watchlist_id)]


@_router.post(
    "/{watchlist_id}/items/remove", summary="Remove symbols", status_code=204, responses=_ERRORS
)
def remove_items(watchlist_id: WatchlistId, body: SymbolList, session: CurrentSession) -> None:
    """Remove symbols; nothing is removed if one of them is not in the watchlist."""
    with _mapped():
        session.watchlists.remove_items(watchlist_id, body.symbols)


@_router.put(
    "/{watchlist_id}/items/order", summary="Reorder symbols", status_code=204, responses=_ERRORS
)
def reorder_items(watchlist_id: WatchlistId, body: SymbolList, session: CurrentSession) -> None:
    """Place the symbols in the order given, which must name each one once."""
    with _mapped():
        session.watchlists.reorder_items(watchlist_id, body.symbols)


@_router.patch(
    "/{watchlist_id}/items/{symbol}", summary="Edit a note", status_code=204, responses=_ERRORS
)
def update_note(
    watchlist_id: WatchlistId,
    symbol: Annotated[str, Path(max_length=32, description="The ticker symbol.")],
    body: NoteChange,
    session: CurrentSession,
) -> None:
    """Change the note kept with a symbol."""
    with _mapped():
        session.watchlists.update_note(watchlist_id, symbol, body.note)


@_router.post("/{watchlist_id}/items/move", summary="Move symbols", responses=_ERRORS)
def move_items(
    watchlist_id: WatchlistId, body: ItemsSend, session: CurrentSession
) -> SkippedResponse:
    """Move symbols to another watchlist. Those it already has stay where they are."""
    with _mapped():
        skipped = session.watchlists.move_items(watchlist_id, body.target_id, body.symbols)
    return SkippedResponse(watchlist_id=body.target_id, symbols=skipped)


@_router.post("/{watchlist_id}/items/copy", summary="Copy symbols", responses=_ERRORS)
def copy_items(
    watchlist_id: WatchlistId, body: ItemsSend, session: CurrentSession
) -> SkippedResponse:
    """Copy symbols to another watchlist, skipping those it already has."""
    with _mapped():
        skipped = session.watchlists.copy_items(watchlist_id, body.target_id, body.symbols)
    return SkippedResponse(watchlist_id=body.target_id, symbols=skipped)
