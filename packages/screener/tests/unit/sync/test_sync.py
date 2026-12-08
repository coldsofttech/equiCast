import threading
from pathlib import Path

import pytest
from equicast_market import Snapshot

from equicast_screener import ScreenerStore
from equicast_screener._errors import InvalidRefreshModeError, InvalidThreadsError
from equicast_screener._models import SyncStatus
from equicast_screener._sync import _settings
from equicast_screener._sync._helpers import _max_threads

from .conftest import Clock, _sync, _wait_until_idle


def test_a_new_sync_is_idle(store: ScreenerStore, clock: Clock) -> None:
    status = _sync(store, clock).status()

    assert status == SyncStatus(
        state="idle",
        done=0,
        total=0,
        last_completed=None,
        refresh_mode=_settings.DEFAULT_MODE,
        ready=0,
        threads=0,
        max_threads=_max_threads(),
    )


def test_the_refresh_mode_and_threads_are_kept_in_the_store(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock)

    sync.set_refresh_mode("weekly")
    sync.set_threads(1)

    assert (sync.refresh_mode, sync.threads) == ("weekly", min(1, _max_threads()))
    with pytest.raises(InvalidRefreshModeError):
        sync.set_refresh_mode("hourly")
    with pytest.raises(InvalidThreadsError):
        sync.set_threads(-1)


def test_start_refreshes_in_the_background(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)

    assert sync.start() is True
    _wait_until_idle(sync)

    assert sync.status().ready == 3
    assert not any(t.name == "screener-sync" for t in threading.enumerate())


def test_start_if_due_follows_the_refresh_mode(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    sync.set_refresh_mode("manual")
    assert sync.start_if_due() is False

    sync.set_refresh_mode("daily")
    assert sync.is_due() is True
    assert sync.start_if_due() is True
    _wait_until_idle(sync)
    assert sync.is_due() is False
    assert sync.start_if_due() is False


def test_a_pause_shows_as_waiting(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    sync._pause._start(patient=False)

    status = sync.status()

    assert status.phase == "waiting"
    assert status.resume_in > 0


def test_the_status_counts_the_securities_with_growth(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    sync.run()
    store._set_cagr("AAPL", 5.0, clock(), [1.0])

    assert sync.status().growth == 1


def test_a_sync_can_be_asked_to_empty_the_write_ahead_log(
    store: ScreenerStore, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(store, "checkpoint", lambda: calls.append("checkpoint"))

    _sync(store, clock).checkpoint()

    assert calls == ["checkpoint"]


def test_a_refresh_starts_again_after_the_cache_file_is_deleted(
    store: ScreenerStore, clock: Clock, tmp_path: Path
) -> None:
    sync = _sync(store, clock)
    assert sync.run() is True
    for suffix in ("", "-wal", "-shm"):
        (tmp_path / f"screener.db{suffix}").unlink(missing_ok=True)

    status = sync.status()
    assert (status.ready, status.last_completed) == (0, None)
    assert sync.restart_if_recreated() is True
    assert sync.restart_if_recreated() is False
    _wait_until_idle(sync)

    status = sync.status()
    assert (status.state, status.ready) == ("idle", 3)


def test_a_lookups_only_start_skips_the_price_step(store: ScreenerStore, clock: Clock) -> None:
    calls: list[list[str]] = []

    def vendor(symbols: list[str]) -> list[Snapshot]:
        calls.append(symbols)
        return []

    sync = _sync(store, clock, vendor)

    assert sync.start(lookups_only=True)
    _wait_until_idle(sync)

    assert calls == []
    assert sync.status().state == "idle"
