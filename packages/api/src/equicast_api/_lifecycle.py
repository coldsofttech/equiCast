"""Starting and stopping the background work that belongs to the whole app."""

from __future__ import annotations

from equicast_api._config import SHUTDOWN_WAIT_SECONDS


def _start_due_syncs() -> None:
    """Refresh each user's Screener data if their refresh mode says it is due.

    Only one download runs at a time, so the users' refreshes take turns.
    """
    from equicast_api._routers._v1._market._common import screener_sync_for
    from equicast_api._sessions import get_equicast

    from equicast_api._market_sync import start_market_sync

    for guid in get_equicast().guids():
        screener_sync_for(guid).start_if_due()
    start_market_sync()


def _shutdown_screener() -> None:
    """Stop every Screener refresh, wait for its threads and empty the caches' write-ahead logs.

    A refresh that was stopped carries on at the next start; what it saved stays.
    """
    from equicast_api._routers._v1._market._common import get_live_quotes, running_syncs

    syncs = running_syncs()
    for sync in syncs:
        sync.stop()
    for sync in syncs:
        sync.stop(wait=SHUTDOWN_WAIT_SECONDS)
    for sync in syncs:
        sync.checkpoint()
    get_live_quotes().stop()
    from equicast_api._market_sync import stop_market_sync

    stop_market_sync(SHUTDOWN_WAIT_SECONDS)
