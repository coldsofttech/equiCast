"""The Screener's refresh status and controls, served under ``/api/v1/market/screener``."""

from fastapi import APIRouter, HTTPException, Response, status

from equicast_api.routers.v1.market.common import SEARCH_ERRORS, CurrentScope, Store, Sync
from equicast_api.schemas.v1 import RefreshModeRequest, ScreenerStatusResponse, ThreadsRequest

router = APIRouter()


@router.get("/screener/status", summary="Get the Screener's refresh status")
def get_screener_status(sync: Sync, store: Store, scope: CurrentScope) -> ScreenerStatusResponse:
    """Return whether the Screener's data is being refreshed, and when it last was."""
    from datetime import UTC, datetime

    current = sync.status()
    if sync.restart_if_recreated():
        # The cache file was deleted while the app ran and made afresh: download it again.
        current = sync.status()
    in_scope = store.scope_symbols(scope, ready_only=True)
    return ScreenerStatusResponse(
        state=current.state,  # type: ignore[arg-type]
        done=current.done,
        total=current.total,
        ready=current.ready,
        last_completed=(
            datetime.fromtimestamp(current.last_completed, UTC) if current.last_completed else None
        ),
        refresh_mode=current.refresh_mode,  # type: ignore[arg-type]
        error=current.error[:200],
        rate_limited=current.rate_limited,
        resume_in=current.resume_in,
        phase=current.phase,  # type: ignore[arg-type]
        threads=current.threads,
        max_threads=current.max_threads,
        growth=current.growth,
        in_scope=current.ready if in_scope is None else len(in_scope),
    )


@router.post(
    "/screener/refresh",
    summary="Refresh the Screener's data now",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    responses={status.HTTP_409_CONFLICT: {"description": "A refresh is already running."}},
)
def refresh_screener(sync: Sync) -> Response:
    """Start refreshing every instrument's figures in the background."""
    if not sync.start(force=True):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="a refresh is already running")
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.post(
    "/screener/reset",
    summary="Clear the Screener's data and download it again",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
)
def reset_screener(sync: Sync, store: Store) -> Response:
    """Forget this user's Screener data, then download it again for their scope.

    A refresh still running is stopped first. The scope, growth years, refresh mode and
    threads are kept, and the shared market data is not touched.
    """
    from equicast_api.config import SHUTDOWN_WAIT_SECONDS

    sync.stop(wait=SHUTDOWN_WAIT_SECONDS)
    store.clear()
    sync.start(force=True)
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.put(
    "/screener/refresh-mode",
    summary="Choose when the Screener's data refreshes",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def set_screener_refresh_mode(body: RefreshModeRequest, sync: Sync) -> Response:
    """Refresh daily (once, when the app first starts that day), weekly, or only on request."""
    sync.set_refresh_mode(body.mode)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/screener/threads",
    summary="Choose how many requests the Screener makes at once",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: SEARCH_ERRORS[422]},
)
def set_screener_threads(body: ThreadsRequest, sync: Sync) -> Response:
    """Fetch the Screener's data on this many threads (0 one after another), up to the CPU count."""
    from equicast_screener import ScreenerInputError

    try:
        sync.set_threads(body.threads)
    except ScreenerInputError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
