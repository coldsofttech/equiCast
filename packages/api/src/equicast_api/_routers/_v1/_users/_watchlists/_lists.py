"""Listing, adding, editing, ordering and deleting watchlists."""

from fastapi import HTTPException, status

from equicast_api._routers._v1._users._watchlists._common import (
    _ERRORS,
    WatchlistId,
    _mapped,
    _new_router,
    _response,
)
from equicast_api._schemas._v1._users._watchlists import (
    WatchlistChanges,
    WatchlistDetails,
    WatchlistOrder,
    WatchlistResponse,
)
from equicast_api._sessions import CurrentSession

_router = _new_router()


@_router.get("", summary="List watchlists")
def list_watchlists(session: CurrentSession) -> list[WatchlistResponse]:
    """Return the watchlists in order, creating the default one on first use."""
    return [_response(watchlist) for watchlist in session.watchlists.list()]


@_router.get("/memberships", summary="List which watchlists hold each symbol")
def list_memberships(session: CurrentSession) -> dict[str, list[int]]:
    """Return, for each watched symbol, the ids of the watchlists that hold it."""
    return session.watchlists.memberships()


@_router.post("", summary="Add a watchlist", status_code=201, responses=_ERRORS)
def create_watchlist(body: WatchlistDetails, session: CurrentSession) -> WatchlistResponse:
    """Add a watchlist. Refused if there is already one with this name."""
    with _mapped():
        return _response(session.watchlists.add(body.name, body.description, body.icon))


@_router.put("/order", summary="Reorder watchlists", responses=_ERRORS)
def reorder_watchlists(body: WatchlistOrder, session: CurrentSession) -> list[WatchlistResponse]:
    """Place the watchlists in the order given, which must name each one once."""
    with _mapped():
        return [_response(watchlist) for watchlist in session.watchlists.reorder(body.ids)]


@_router.patch("/{watchlist_id}", summary="Edit a watchlist", responses=_ERRORS)
def update_watchlist(
    watchlist_id: WatchlistId, body: WatchlistChanges, session: CurrentSession
) -> WatchlistResponse:
    """Change a watchlist's name, description or icon; fields left out stay as they are."""
    with _mapped():
        current = session.watchlists.get(watchlist_id)
        name = current.name if body.name is None else body.name
        description = current.description if body.description is None else body.description
        icon = body.icon if "icon" in body.model_fields_set else current.icon
        return _response(session.watchlists.update(watchlist_id, name, description, icon))


@_router.delete("/{watchlist_id}", summary="Delete a watchlist", status_code=204, responses=_ERRORS)
def delete_watchlist(
    watchlist_id: WatchlistId, session: CurrentSession, confirm: bool = False
) -> None:
    """Delete a watchlist. One that has symbols is only deleted with ``confirm=true``.

    The default watchlist is never deleted.
    """
    with _mapped():
        current = session.watchlists.get(watchlist_id)
        if not confirm and current.item_count and not current.is_default:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail="this watchlist is not empty; confirm to delete it",
            )
        session.watchlists.delete(watchlist_id)


@_router.put("/{watchlist_id}/default", summary="Set the default watchlist", responses=_ERRORS)
def set_default_watchlist(watchlist_id: WatchlistId, session: CurrentSession) -> WatchlistResponse:
    """Make this the watchlist symbols are added to when none is named."""
    with _mapped():
        return _response(session.watchlists.set_default(watchlist_id))


@_router.put("/{watchlist_id}/pin", summary="Pin a watchlist", responses=_ERRORS)
def pin_watchlist(watchlist_id: WatchlistId, session: CurrentSession) -> WatchlistResponse:
    """Pin a watchlist. Refused once five are pinned."""
    with _mapped():
        return _response(session.watchlists.set_pinned(watchlist_id, True))


@_router.delete("/{watchlist_id}/pin", summary="Unpin a watchlist", responses=_ERRORS)
def unpin_watchlist(watchlist_id: WatchlistId, session: CurrentSession) -> WatchlistResponse:
    """Unpin a watchlist."""
    with _mapped():
        return _response(session.watchlists.set_pinned(watchlist_id, False))
