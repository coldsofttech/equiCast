"""Tests for starting and stopping the background work of the whole app."""

import pytest
from equicast import EquiCast

from equicast_api import _lifecycle as lifecycle
from equicast_api._config import SHUTDOWN_WAIT_SECONDS
from equicast_api._routers._v1._market import _common as common


class FakeSync:
    def __init__(self, due: bool = True) -> None:
        self.due = due
        self.started = 0
        self.stops: list[float | None] = []
        self.checkpoints = 0

    def start_if_due(self) -> bool:
        self.started += 1
        return self.due

    def stop(self, *, wait: float | None = None) -> None:
        self.stops.append(wait)

    def checkpoint(self) -> None:
        self.checkpoints += 1


def _register(*names: str) -> list[str]:
    from equicast_api._sessions import get_equicast

    equicast: EquiCast = get_equicast()
    for name in names:
        equicast.register(name, "correct horse battery")
    return equicast.guids()


# --- _start_due_syncs ----------------------------------------------------------------------------


def test_every_users_due_refresh_is_started(monkeypatch: pytest.MonkeyPatch) -> None:
    guids = _register("alice", "bob")
    syncs = {guid: FakeSync() for guid in guids}
    monkeypatch.setattr(common, "screener_sync_for", lambda guid: syncs[guid])
    lifecycle._start_due_syncs()
    assert [sync.started for sync in syncs.values()] == [1, 1]


def test_no_user_means_no_sync(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    monkeypatch.setattr(common, "screener_sync_for", lambda guid: asked.append(guid))
    lifecycle._start_due_syncs()
    assert asked == []


# --- _shutdown_screener --------------------------------------------------------------------------


def test_shutdown_stops_every_sync_then_waits_for_each(monkeypatch: pytest.MonkeyPatch) -> None:
    first, second = FakeSync(), FakeSync()
    monkeypatch.setitem(common._SYNCS, "a", first)
    monkeypatch.setitem(common._SYNCS, "b", second)
    lifecycle._shutdown_screener()
    for sync in (first, second):
        assert sync.stops[0] is None
        assert sync.stops[1] == pytest.approx(SHUTDOWN_WAIT_SECONDS, abs=0.5)
        assert len(sync.stops) == 2


def test_shutdown_empties_every_write_ahead_log_after_the_syncs_stopped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order: list[str] = []

    class Sync(FakeSync):
        def stop(self, *, wait: float | None = None) -> None:
            order.append("stop" if wait else "ask")

        def checkpoint(self) -> None:
            order.append("checkpoint")

    monkeypatch.setitem(common._SYNCS, "a", Sync())
    lifecycle._shutdown_screener()
    assert order == ["ask", "stop", "checkpoint"]


def test_shutdown_stops_the_live_prices(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list[str] = []

    class FakeLive:
        def stop(self) -> None:
            events.append("live")

    monkeypatch.setattr(common, "get_live_quotes", lambda: FakeLive())
    lifecycle._shutdown_screener()
    assert events == ["live"]


def test_shutdown_with_nothing_running_is_harmless() -> None:
    lifecycle._shutdown_screener()
    assert common.running_syncs() == []
