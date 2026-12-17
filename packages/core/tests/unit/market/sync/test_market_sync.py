"""The market database and the background sync, against a fake vendor."""

import datetime as dt
import time
from pathlib import Path
from typing import Any

import pytest

from equicast.errors import InvalidThreadsError, MarketDataError
from equicast.market import MarketSync, Snapshot
from equicast.market._db import _MarketDatabase
from equicast.market._models import IntradayBar, PriceBar
from equicast.market._store import _MarketStore


class _Vendor:
    def snapshots(self, symbols: list[str]) -> Any:
        return [
            Snapshot(s, price=10.0, currency="GBp", change_percent=1.0)
            for s in symbols
            if s != "NONE"
        ]

    def recent_history(self, symbol: str, years: int) -> Any:
        return [PriceBar(dt.date(2026, 1, 2), 1, 2, 0.5, 1.5, 10)]

    history = recent_history

    def intraday(self, symbol: str, interval: str) -> Any:
        from equicast.market import IntradaySeries

        now = dt.datetime.now(dt.UTC)
        return IntradaySeries([IntradayBar(now, 1, 2, 0.5, 1.5, 10)])

    def details(self, symbol: str) -> Any:
        if symbol == "BAD":
            raise MarketDataError("down")

    def fundamentals(self, symbol: str) -> Any:
        return None

    events = dividends = news = profile = fundamentals

    def icon(self, website: str) -> Any:
        return b"png"


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))


def _run(sync: MarketSync) -> None:
    sync.start()
    while sync.status().state == "running":
        time.sleep(0.02)


def test_run_stores_prices_fx_and_bars(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: ["AAA"], lambda: {"USD"})
    _run(sync)
    status = sync.status()
    assert status.state == "idle"
    assert status.pending == 0
    assert status.last_completed is not None
    assert set(store._prices(["AAA", "GBPUSD=X"])) == {"AAA", "GBPUSD=X"}
    assert len(store._bars("AAA")) == 1


def test_failing_symbol_is_skipped_and_backed_off(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: ["AAA", "BAD", "NONE"])
    _run(sync)
    assert "AAA" in store._prices(["AAA", "NONE"])
    assert "NONE" not in store._prices(["NONE"])
    assert store._states(["BAD"])[("BAD", "instrument")][1] == 1
    assert sync.start_if_due() is False  # the failures are not due again yet


def test_request_puts_symbol_first(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: ["AAA", "BBB"])
    sync._queue.append("BBB")
    assert sync._scope() == ["BBB", "AAA"]


def test_threads_are_validated_and_kept(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: [])
    sync.set_threads(1)
    assert sync.threads == 1
    with pytest.raises(InvalidThreadsError):
        sync.set_threads(-1)


def test_database_is_rebuilt_when_deleted(tmp_path: Path) -> None:
    db = _MarketDatabase(tmp_path / "market.db")
    db.engine.dispose()
    (tmp_path / "market.db").unlink()
    assert db.ensure() is True


def test_asking_for_an_unstored_price_fetches_it_in_the_background(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: ["AAA"])
    assert sync.quotes(["aaa"]) == {}  # nothing stored yet, and the call did not wait
    while sync.status().state == "running":
        time.sleep(0.02)
    assert "AAA" in sync.quotes(["aaa"])


def test_intraday_bars_are_kept_only_for_their_tier(store: _MarketStore) -> None:
    now = dt.datetime.now(dt.UTC)
    old, new = now - dt.timedelta(days=10), now - dt.timedelta(hours=2)
    bars = [IntradayBar(t, 1, 2, 0.5, 1.5, 10) for t in (old, new)]
    store._save_intraday("AAA", "5m", bars, keep_days=7)
    assert len(store._intraday("AAA", "5m")) == 1  # the 10-day-old bar is outside the 7 days
    store._save_intraday("AAA", "1h", bars, keep_days=31)
    assert len(store._intraday("AAA", "1h")) == 2


def test_daily_top_up_rewrites_only_recent_days(store: _MarketStore) -> None:
    days = [PriceBar(dt.date(2026, 1, d), 1, 2, 0.5, float(d), 10) for d in range(1, 21)]
    store._save_bars("AAA", days)
    changed = [PriceBar(b.day, 9, 9, 9, 9, 9) for b in days]
    store._save_bars("AAA", changed, since="2026-01-15")
    closes = {b["day"]: b["close"] for b in store._bars("AAA")}
    assert closes["2026-01-10"] == 10.0
    assert closes["2026-01-16"] == 9


def test_documents_round_trip_compressed(store: _MarketStore) -> None:
    store._save_document("AAA", "news", [{"title": "x" * 1000}])
    assert (store._document("AAA", "news") or ([],))[0] == [{"title": "x" * 1000}]


def test_refresh_interval_starts_from_the_shortest_users_choice_and_is_kept(
    store: _MarketStore,
) -> None:
    sync = MarketSync(store, _Vendor(), lambda: [], initial_minutes=lambda: 3)
    assert sync.refresh_minutes == 3
    sync._initial_minutes = lambda: 9
    assert sync.refresh_minutes == 3  # kept once read


def test_refresh_interval_is_validated_and_applies_at_once(store: _MarketStore) -> None:
    from equicast.errors import InvalidRefreshIntervalError

    sync = MarketSync(store, _Vendor(), lambda: ["AAA"])
    _run(sync)
    sync.set_refresh_minutes(1)
    assert sync.refresh_minutes == 1
    assert (store._states(["AAA"])[("AAA", "price")][2] or "") <= (
        dt.datetime.now(dt.UTC) + dt.timedelta(minutes=1, seconds=2)
    ).isoformat()
    with pytest.raises(InvalidRefreshIntervalError):
        sync.set_refresh_minutes(0)
