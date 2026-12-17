import datetime as dt
import time
from pathlib import Path
from typing import Any

import pytest

from equicast.market import IntradaySeries, MarketSync, Snapshot
from equicast.market._db import _MarketDatabase
from equicast.market._models import IntradayBar, PriceBar
from equicast.market._store import _MarketStore


class _Vendor:
    def snapshots(self, symbols: list[str]) -> Any:
        return [Snapshot(s, price=10.0, currency="USD", change_percent=1.0) for s in symbols]

    def recent_history(self, symbol: str, years: int) -> Any:
        return [PriceBar(dt.date(2026, 1, 2), 1, 2, 0.5, 1.5, 10)]

    history = recent_history

    def intraday(self, symbol: str, interval: str) -> Any:
        return IntradaySeries([IntradayBar(dt.datetime.now(dt.UTC), 1, 2, 0.5, 1.5, 10)])

    def details(self, symbol: str) -> Any:
        return None

    events = dividends = news = profile = fundamentals = details

    def icon(self, website: str) -> Any:
        return b"png"


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))


def _wait(sync: MarketSync) -> None:
    while sync.status().state == "running":
        time.sleep(0.02)


def test_closes_are_queued_when_missing_then_read_from_the_database(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: ["AAA"], lambda: {"GBP"})
    assert sync.closes(["aaa"]) == {}  # nothing stored yet, and the call did not wait
    _wait(sync)
    assert sync.closes(["aaa"]) == {"AAA": (["2026-01-02"], [1.5])}
    assert len(sync.closes(["aaa"], "1h")["AAA"][0]) == 1


def test_fx_pairs_keep_their_daily_bars(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: ["AAA"], lambda: {"GBP"})
    sync.start()
    _wait(sync)
    assert "USDGBP=X" in sync.closes(["USDGBP=X"])


def test_history_and_instrument_details_are_fetched_at_the_same_time(store: _MarketStore) -> None:
    import threading

    details_called = threading.Event()
    seen = []

    class Vendor(_Vendor):
        def intraday(self, symbol: str, interval: str) -> Any:
            # Only true if the instrument lane ran while the history lane was still going.
            seen.append(details_called.wait(5))
            return super().intraday(symbol, interval)

        def details(self, symbol: str) -> Any:
            details_called.set()

    sync = MarketSync(store, Vendor(), lambda: ["AAA"], lambda: set())
    sync.start()
    _wait(sync)
    assert seen
    assert all(seen)
