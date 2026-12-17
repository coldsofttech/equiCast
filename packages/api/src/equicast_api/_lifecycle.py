"""Starting and stopping the background work that belongs to the whole app."""

from __future__ import annotations

from equicast_api._config import SHUTDOWN_WAIT_SECONDS


def _start_due_syncs() -> None:
    """Refresh each user's Screener data if their refresh mode says it is due.

    Only one download runs at a time, so the users' refreshes take turns.
    """
    from equicast_api._market_sync import start_market_sync
    from equicast_api._routers._v1._market._common import screener_sync_for
    from equicast_api._sessions import get_equicast

    for guid in get_equicast().guids():
        screener_sync_for(guid).start_if_due()
    start_market_sync()


def _shutdown_screener() -> None:
    """Stop every Screener refresh, wait for its threads and empty the caches' write-ahead logs.

    A refresh that was stopped carries on at the next start; what it saved stays.
    """
    import time

    from equicast_api._prefetch import get_history_prefetch
    from equicast_api._routers._v1._market._common import get_live_quotes, running_syncs

    syncs = running_syncs()
    for sync in syncs:
        sync.stop()
    deadline = time.monotonic() + SHUTDOWN_WAIT_SECONDS  # one wait shared by every sync
    for sync in syncs:
        sync.stop(wait=max(0.0, deadline - time.monotonic()))
    for sync in syncs:
        sync.checkpoint()
    get_live_quotes().stop()
    if get_history_prefetch.cache_info().currsize:
        get_history_prefetch().stop(SHUTDOWN_WAIT_SECONDS)
    from equicast_api._market_sync import stop_market_sync

    stop_market_sync(SHUTDOWN_WAIT_SECONDS)
