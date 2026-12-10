from pathlib import Path

from equicast.screener import ScreenerStore

from .conftest import STOCK_QUOTES, STOCKS, make_sync, wait_until


def _delete(path: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)


def test_a_cache_deleted_between_refreshes_is_rebuilt(store: ScreenerStore, path: Path) -> None:
    sync = make_sync(store, STOCKS, STOCK_QUOTES)
    assert sync.start_if_due() is True
    wait_until(lambda: sync.status().state == "idle")
    assert sync.start_if_due() is False
    # "idle" is reported before the thread has closed the file, which Windows needs to delete it.
    sync.stop(wait=10)
    _delete(path)

    assert sync.status().ready == 0
    assert sync.restart_if_recreated() is True
    wait_until(lambda: sync.status().state == "idle")

    status = sync.status()
    assert (status.ready, status.error) == (3, "")
    assert sync.restart_if_recreated() is False


def test_checkpoint_keeps_the_data_for_the_next_start(store: ScreenerStore, path: Path) -> None:
    sync = make_sync(store, STOCKS, STOCK_QUOTES)
    sync.run()

    sync.checkpoint()

    wal = path.with_name(path.name + "-wal")
    assert not wal.exists() or wal.stat().st_size == 0
    assert len(ScreenerStore(path).search("BIG", 5)) == 1
