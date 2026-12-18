"""The market data sync's status and controls, served under ``/api/v1/market/sync``."""

from typing import Annotated

from equicast.market import MarketSync
from fastapi import APIRouter, Depends, HTTPException, Response, status

from equicast_api._market_sync import get_market_sync
from equicast_api._schemas._v1 import (
    MarketSyncStatusResponse,
    RefreshMinutesRequest,
    ThreadsRequest,
)

router = APIRouter()

Syncer = Annotated[MarketSync, Depends(get_market_sync)]


@router.get("/sync/status", summary="Get the market data sync's status")
def get_market_sync_status(sync: Syncer) -> MarketSyncStatusResponse:
    """Return whether market data is being fetched, its progress and when it last finished.

    The data is shared by every user. Prices, history and instrument data of every held and
    watched symbol are kept up to date in the background and read from there by the screens.
    """
    from datetime import datetime
    from typing import Any, cast

    current = sync.status()
    return MarketSyncStatusResponse(
        state=cast("Any", current.state),
        done=current.done,
        total=current.total,
        pending=current.pending,
        last_completed=(
            datetime.fromisoformat(current.last_completed) if current.last_completed else None
        ),
        error=(current.error or "")[:200],
        rate_limited=current.rate_limited,
        threads=current.threads,
        max_threads=current.max_threads,
        refresh_minutes=current.refresh_minutes,
    )


@router.post(
    "/sync/refresh",
    summary="Fetch market data now",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    responses={status.HTTP_409_CONFLICT: {"description": "A run is already in progress."}},
)
def refresh_market_data(sync: Syncer) -> Response:
    """Start fetching whatever market data is due, in the background.

    A run already in progress is stopped and started again with the current settings.
    """
    if not sync.start(force=True):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="a run is already in progress")
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.put(
    "/sync/threads",
    summary="Choose how many market data requests run at once",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid thread count."}},
)
def set_market_sync_threads(body: ThreadsRequest, sync: Syncer) -> Response:
    """Fetch market data on this many threads (0 one after another), up to the CPU count."""
    from equicast.errors import InvalidThreadsError

    try:
        sync.set_threads(body.threads)
    except InvalidThreadsError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/sync/refresh-minutes",
    summary="Choose how often prices are refreshed",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid interval."}},
)
def set_market_sync_refresh_minutes(body: RefreshMinutesRequest, sync: Syncer) -> Response:
    """Fetch the latest prices again this often. It applies to everyone on this computer."""
    from equicast.errors import InvalidRefreshIntervalError

    try:
        sync.set_refresh_minutes(body.minutes)
    except InvalidRefreshIntervalError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/sync/search-active",
    summary="Tell the market data sync a search is open",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def hold_market_sync_for_search(sync: Syncer) -> Response:
    """Make the sync leave the data vendor to the search for the next few seconds.

    With several sync threads one is left free; with one thread the sync waits. Call it again
    while the search stays open.
    """
    sync.hold_for_search()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
