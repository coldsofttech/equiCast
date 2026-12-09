from pathlib import Path

import pytest

from equicast.errors import MarketDataError, RateLimitError
from equicast.market import Snapshot
from equicast.screener import ScreenerStore, ScreenerSync, ScreenFilter
from equicast.screener._sync import _settings
from equicast.screener._sync._download_slot import _DOWNLOAD_SLOT

from ..conftest import NOON, Clock, Deleter, Vendor, _sync


def test_only_one_refresh_runs_at_a_time(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    sync._state = "running"

    assert sync.run() is False
    assert sync.start() is False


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
    assert store._counts()[1] == 0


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
    monkeypatch.setattr(_settings, "_RATE_LIMIT_WAITS", ())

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


def test_a_refresh_that_never_gets_the_download_slot_ends_idle(
    store: ScreenerStore, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_DOWNLOAD_SLOT, "acquire", lambda stop: False)
    vendor = Vendor()
    sync = _sync(store, clock, vendor)

    assert sync.run() is False

    assert sync.status().state == "idle"
    assert vendor.batches == []
