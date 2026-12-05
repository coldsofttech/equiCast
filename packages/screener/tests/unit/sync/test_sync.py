import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from equicast_market import MarketDataError, RateLimitError, Snapshot

from equicast_screener import ScreenerStore, ScreenerSync, ScreenFilter
from equicast_screener.errors import InvalidRefreshModeError, InvalidThreadsError
from equicast_screener.models import Listing, Scope, ScopeRule, SyncStatus
from equicast_screener.sync import settings
from equicast_screener.sync.helpers import all_listings, max_threads

from .conftest import NOON, Clock

LISTINGS = [Listing(s, s, "EQUITY", "NMS", "us", "USD") for s in ("AAPL", "MSFT", "NVDA")]


class Vendor:
    """A stand-in for the vendor that answers every symbol and records the batches asked for."""

    def __init__(self) -> None:
        self.batches: list[list[str]] = []

    def __call__(self, symbols: list[str]) -> list[Snapshot]:
        self.batches.append(symbols)
        return [Snapshot(s, price=10.0, market_cap=1e9, currency="USD") for s in symbols]


def _sync(
    store: ScreenerStore,
    clock: Clock,
    vendor: Callable[[list[str]], list[Snapshot]] | None = None,
    **kwargs: Any,
) -> ScreenerSync:
    return ScreenerSync(store, vendor or Vendor(), listings=lambda: LISTINGS, clock=clock, **kwargs)


def _wait_until_idle(sync: ScreenerSync) -> None:
    deadline = time.monotonic() + 10
    while sync.status().state == "running" and time.monotonic() < deadline:
        time.sleep(0.01)


def test_the_catalog_and_the_wall_clock_are_the_defaults(store: ScreenerStore) -> None:
    sync = ScreenerSync(store, Vendor())

    assert sync._listings is all_listings
    assert sync._clock is time.time


def test_a_new_sync_is_idle(store: ScreenerStore, clock: Clock) -> None:
    status = _sync(store, clock).status()

    assert status == SyncStatus(
        state="idle",
        done=0,
        total=0,
        last_completed=None,
        refresh_mode=settings.DEFAULT_MODE,
        ready=0,
        threads=0,
        max_threads=max_threads(),
    )


def test_the_refresh_mode_and_threads_are_kept_in_the_store(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock)

    sync.set_refresh_mode("weekly")
    sync.set_threads(1)

    assert (sync.refresh_mode, sync.threads) == ("weekly", min(1, max_threads()))
    with pytest.raises(InvalidRefreshModeError):
        sync.set_refresh_mode("hourly")
    with pytest.raises(InvalidThreadsError):
        sync.set_threads(-1)


def test_a_refresh_fetches_every_listing(store: ScreenerStore, clock: Clock) -> None:
    vendor = Vendor()
    sync = _sync(store, clock, vendor)

    assert sync.run() is True

    fetched = {symbol for batch in vendor.batches for symbol in batch}
    assert fetched == {"AAPL", "MSFT", "NVDA"}
    status = sync.status()
    assert (status.state, status.done, status.total, status.ready) == ("idle", 3, 3, 3)
    assert status.last_completed == NOON
    assert len(store.query(ScreenFilter()).rows) == 3


def test_batches_follow_the_configured_size(
    store: ScreenerStore, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "BATCH_SIZE", 2)
    vendor = Vendor()

    _sync(store, clock, vendor).run()

    assert [len(batch) for batch in vendor.batches] == [2, 1]


def test_a_second_refresh_leaves_fresh_rows_unless_forced(
    store: ScreenerStore, clock: Clock
) -> None:
    vendor = Vendor()
    sync = _sync(store, clock, vendor)
    sync.run()
    vendor.batches.clear()

    sync.run()
    assert vendor.batches == []

    sync.run(force=True)
    assert {s for batch in vendor.batches for s in batch} == {"AAPL", "MSFT", "NVDA"}


def test_only_one_refresh_runs_at_a_time(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    sync._state = "running"

    assert sync.run() is False
    assert sync.start() is False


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


def test_stopping_ends_the_refresh_before_the_next_batch_is_saved(
    store: ScreenerStore, clock: Clock
) -> None:
    holder: dict[str, ScreenerSync] = {}

    def vendor(symbols: list[str]) -> list[Snapshot]:
        holder["sync"].stop()
        return Vendor()(symbols)

    sync = holder["sync"] = _sync(store, clock, vendor)

    assert sync.run() is False
    assert sync.status().state == "idle"
    assert store.counts()[1] == 0


def test_a_vendor_error_fails_the_refresh_with_its_message(
    store: ScreenerStore, clock: Clock
) -> None:
    def vendor(symbols: list[str]) -> list[Snapshot]:
        raise MarketDataError("offline")

    sync = _sync(store, clock, vendor)

    assert sync.run() is False
    status = sync.status()
    assert (status.state, status.error, status.rate_limited) == ("failed", "offline", False)


def test_a_rate_limit_fails_the_refresh_as_limited(
    store: ScreenerStore, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "RATE_LIMIT_WAITS", ())

    def vendor(symbols: list[str]) -> list[Snapshot]:
        raise RateLimitError("slow down")

    sync = _sync(store, clock, vendor)

    assert sync.run() is False
    status = sync.status()
    assert status.state == "failed"
    assert status.rate_limited is True
    assert "limiting requests" in status.error


def test_an_unexpected_error_is_raised_and_the_refresh_marked_failed(
    store: ScreenerStore, clock: Clock
) -> None:
    def vendor(symbols: list[str]) -> list[Snapshot]:
        raise RuntimeError("bug")

    sync = _sync(store, clock, vendor)

    with pytest.raises(RuntimeError, match="bug"):
        sync.run()
    status = sync.status()
    assert (status.state, status.error) == ("failed", "the data could not be refreshed")


def test_a_new_refresh_clears_the_last_failure(store: ScreenerStore, clock: Clock) -> None:
    failing = {"on": True}

    def vendor(symbols: list[str]) -> list[Snapshot]:
        if failing["on"]:
            raise MarketDataError("offline")
        return Vendor()(symbols)

    sync = _sync(store, clock, vendor)
    sync.run()
    failing["on"] = False

    assert sync.run() is True
    assert (sync.status().state, sync.status().error) == ("idle", "")


def test_other_currencies_are_converted_with_the_vendors_rate(
    store: ScreenerStore, clock: Clock
) -> None:
    listings = [Listing("SAP", "SAP", "EQUITY", "XETRA", "de", "EUR")]

    def vendor(symbols: list[str]) -> list[Snapshot]:
        return [
            Snapshot("EURUSD=X", price=1.5)
            if s == "EURUSD=X"
            else Snapshot(s, price=10.0, market_cap=1e9, currency="EUR")
            for s in symbols
        ]

    sync = ScreenerSync(store, vendor, listings=lambda: listings, clock=clock)
    sync.run()

    assert store.query(ScreenFilter()).rows[0].market_cap_usd == 1.5e9


def test_lookups_run_after_the_prices_when_a_source_is_given(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock, website=lambda symbol: f"https://{symbol.lower()}.example")

    assert sync.run() is True

    websites = {row.symbol: row.website for row in store.query(ScreenFilter()).rows}
    assert websites["AAPL"] == "https://aapl.example"


def test_the_phase_is_prices_until_lookups_begin(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)

    assert sync.status().phase == "prices"
    sync._begin_profiles(10, 4)
    status = sync.status()
    assert (status.phase, status.total, status.done) == ("profiles", 10, 4)
    sync._advance()
    assert sync.status().done == 5


def test_a_pause_shows_as_waiting(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    sync._pause._start(patient=False)

    status = sync.status()

    assert status.phase == "waiting"
    assert status.resume_in > 0


def test_only_the_securities_in_scope_are_looked_up(store: ScreenerStore, clock: Clock) -> None:
    looked_up: list[str] = []

    def website(symbol: str) -> str:
        looked_up.append(symbol)
        return "https://x.example"

    sync = _sync(
        store,
        clock,
        website=website,
        scope=lambda: Scope(rules=(ScopeRule("tickers", ("MSFT",)),)),
    )

    assert sync.run() is True

    assert looked_up == ["MSFT"]
    assert sync.status().total == 1


def test_the_status_counts_the_securities_with_growth(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    sync.run()
    store.set_cagr("AAPL", 5.0, clock(), [1.0])

    assert sync.status().growth == 1


def test_the_lookup_speed_is_unknown_until_enough_has_been_looked_up(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock)

    assert sync.lookup_speed() is None
    sync._begin_profiles(100, 0)
    clock.now += 10
    for _ in range(settings.MIN_MEASURED_LOOKUPS - 1):
        sync._advance()
    assert sync.lookup_speed() is None


def test_the_lookup_speed_is_measured_and_kept_when_the_refresh_ends(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock)
    sync._begin_profiles(100, 0)
    clock.now += 10
    for _ in range(40):
        sync._advance()

    assert sync.lookup_speed() == 4.0
    sync._remember_speed()
    assert _sync(store, clock).lookup_speed() == 4.0


def test_the_write_ahead_log_is_emptied_when_a_refresh_ends(
    store: ScreenerStore, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(store, "checkpoint", lambda: calls.append("checkpoint"))

    assert _sync(store, clock).run() is True

    assert calls == ["checkpoint"]


def test_the_write_ahead_log_is_emptied_when_a_refresh_is_stopped_or_fails(
    store: ScreenerStore, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(store, "checkpoint", lambda: calls.append("checkpoint"))

    def failing(symbols: list[str]) -> list[Snapshot]:
        raise MarketDataError("down")

    assert _sync(store, clock, failing).run() is False

    assert calls == ["checkpoint"]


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


class Deleter:
    """Deletes the cache file the first time it is called, then answers as the vendor would."""

    def __init__(self, store: ScreenerStore, path: Path) -> None:
        self.store = store
        self.path = path
        self.calls = 0
        self.restarted: list[bool] = []
        self.sync: ScreenerSync | None = None

    def delete(self) -> None:
        self.calls += 1
        if self.calls > 1:
            return
        for suffix in ("", "-wal", "-shm"):
            self.path.with_name(self.path.name + suffix).unlink(missing_ok=True)
        self.store.counts()  # something else reopens the store, which makes the file afresh
        assert self.sync is not None
        self.restarted.append(self.sync.restart_if_recreated())


def test_a_refresh_in_its_second_phase_starts_over_when_the_file_is_deleted(
    store: ScreenerStore, clock: Clock, tmp_path: Path
) -> None:
    vendor = Vendor()
    deleter = Deleter(store, tmp_path / "screener.db")

    def website(symbol: str) -> str:
        deleter.delete()
        return f"https://{symbol.lower()}.example"

    sync = _sync(store, clock, vendor, website=website)
    deleter.sync = sync

    assert sync.run() is True

    # Prices were fetched again for every security, and the lookups then ran on the new file.
    fetched = [symbol for batch in vendor.batches for symbol in batch]
    assert sorted(fetched) == sorted(["AAPL", "MSFT", "NVDA"] * 2)
    rows = {row.symbol: row.website for row in store.query(ScreenFilter()).rows}
    assert rows == {s: f"https://{s.lower()}.example" for s in ("AAPL", "MSFT", "NVDA")}
    status = sync.status()
    assert (status.state, status.error, status.ready) == ("idle", "", 3)
    assert status.last_completed == NOON
    # A second refresh was not started while the first one wound down.
    assert deleter.restarted == [False]


def test_a_refresh_in_its_first_phase_starts_over_when_the_file_is_deleted(
    store: ScreenerStore, clock: Clock, tmp_path: Path
) -> None:
    deleter = Deleter(store, tmp_path / "screener.db")
    vendor = Vendor()

    def deleting_vendor(symbols: list[str]) -> list[Snapshot]:
        deleter.delete()
        return vendor(symbols)

    sync = _sync(store, clock, deleting_vendor)
    deleter.sync = sync

    assert sync.run() is True

    assert len(store.query(ScreenFilter()).rows) == 3
    assert sync.status().state == "idle"
    assert deleter.restarted == [False]


def test_a_stopped_refresh_is_not_restarted_by_a_deleted_file(
    store: ScreenerStore, clock: Clock, tmp_path: Path
) -> None:
    deleter = Deleter(store, tmp_path / "screener.db")
    vendor = Vendor()

    def stopping_vendor(symbols: list[str]) -> list[Snapshot]:
        deleter.delete()
        assert deleter.sync is not None
        deleter.sync.stop()
        return vendor(symbols)

    sync = _sync(store, clock, stopping_vendor)
    deleter.sync = sync

    assert sync.run() is False

    assert sync.status().state == "idle"
    assert deleter.calls == 1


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
