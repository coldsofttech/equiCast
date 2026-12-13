import threading
import time

import pytest

from equicast.errors import MarketDataError, RateLimitError
from equicast.market import Snapshot
from equicast.screener import ScreenerStore, ScreenFilter
from equicast.screener._sync import _settings

from .conftest import Vendor, _sync, _wait


def test_a_rate_limit_is_waited_out_and_the_refresh_carries_on(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_settings, "_RATE_LIMIT_WAITS", (0.05,))
    limited = {"left": 1}
    vendor = Vendor()

    def flaky(symbols: list[str]) -> list[Snapshot]:
        if limited["left"]:
            limited["left"] -= 1
            raise RateLimitError("slow down")
        return vendor(symbols)

    sync = _sync(store, flaky, clock=time.time)  # the pause is measured on the sync's clock

    assert sync.run() is True
    assert store._counts() == (4, 4)
    assert sync.status().resume_in == 0


def test_a_rate_limit_that_does_not_lift_fails_the_refresh_and_the_next_one_finishes_it(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_settings, "_RATE_LIMIT_WAITS", ())
    vendor = Vendor()
    state = {"limited": True}

    def vendor_limited(symbols: list[str]) -> list[Snapshot]:
        if state["limited"]:
            raise RateLimitError("slow down")
        return vendor(symbols)

    sync = _sync(store, vendor_limited)

    assert sync.run() is False
    failed = sync.status()
    assert (failed.state, failed.rate_limited) == ("failed", True)
    assert store._counts() == (4, 0)

    state["limited"] = False
    assert sync.run() is True
    assert sync.status().state == "idle"
    assert store._counts() == (4, 4)


def test_a_vendor_that_goes_offline_keeps_what_was_already_stored(store: ScreenerStore) -> None:
    _sync(store).run()
    before = store.query(ScreenFilter(size=100))

    def offline(symbols: list[str]) -> list[Snapshot]:
        raise MarketDataError("offline")

    failing = _sync(store, offline)
    assert failing.run(force=True) is False

    status = failing.status()
    assert (status.state, status.error) == ("failed", "offline")
    assert store.query(ScreenFilter(size=100)) == before


def test_a_stopped_refresh_carries_on_at_the_next_one(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_settings, "BATCH_SIZE", 1)
    started, release = threading.Event(), threading.Event()
    vendor = Vendor()

    def slow(symbols: list[str]) -> list[Snapshot]:
        started.set()
        release.wait(10)
        return vendor(symbols)

    sync = _sync(store, slow)
    assert sync.start() is True
    assert started.wait(10)

    sync.stop()
    release.set()
    _wait(lambda: sync.status().state != "running")

    assert sync.status().state == "idle"
    assert store._counts()[1] < 4

    assert sync.run() is True
    assert store._counts() == (4, 4)


def test_the_screener_can_be_read_while_a_refresh_is_running(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_settings, "BATCH_SIZE", 1)
    vendor = Vendor()
    reached, release = threading.Event(), threading.Event()

    def gated(symbols: list[str]) -> list[Snapshot]:
        if len(vendor.batches) >= 2:
            reached.set()
            release.wait(10)
        return vendor(symbols)

    sync = _sync(store, gated)
    sync.start()
    assert reached.wait(10)

    status = sync.status()
    page = store.query(ScreenFilter(size=100))
    release.set()
    _wait(lambda: sync.status().state != "running")

    assert status.state == "running"
    assert 0 < status.done < status.total
    assert len(page.rows) == status.ready >= 1
    assert sync.status().ready == 4


def test_only_one_refresh_runs_at_a_time(store: ScreenerStore) -> None:
    started, release = threading.Event(), threading.Event()
    vendor = Vendor()

    def slow(symbols: list[str]) -> list[Snapshot]:
        started.set()
        release.wait(10)
        return vendor(symbols)

    sync = _sync(store, slow)
    assert sync.start() is True
    assert started.wait(10)

    assert sync.start() is False
    assert sync.run() is False

    release.set()
    _wait(lambda: sync.status().state != "running")
    assert store._counts() == (4, 4)
