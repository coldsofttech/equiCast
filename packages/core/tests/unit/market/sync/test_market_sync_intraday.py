import datetime as dt
import time
from pathlib import Path
from typing import Any

import pytest

from equicast.market import IntradaySeries, MarketSync
from equicast.market._db import _MarketDatabase
from equicast.market._models import IntradayBar
from equicast.market._store import _MarketStore

_START = dt.datetime(2026, 3, 2, 14, 30, tzinfo=dt.UTC)
_END = dt.datetime(2026, 3, 2, 21, tzinfo=dt.UTC)


class _Vendor:
    def snapshots(self, symbols: list[str]) -> Any:
        return []

    def intraday(self, symbol: str, interval: str) -> Any:
        bar = IntradayBar(dt.datetime.now(dt.UTC), 1, 2, 0.5, 1.5, 10)
        return IntradaySeries([bar], _START, _END)

    def recent_history(self, symbol: str, years: int) -> Any:
        return []

    history = recent_history

    def details(self, symbol: str) -> Any:
        return None

    events = dividends = news = profile = fundamentals = details

    def icon(self, website: str) -> Any:
        return None


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))


def _wait(sync: MarketSync) -> None:
    while sync.status().state == "running":
        time.sleep(0.02)


def test_intraday_is_queued_when_missing_then_read_with_its_session(store: _MarketStore) -> None:
    sync = MarketSync(store, _Vendor(), lambda: ["AAA"], lambda: {"GBP"})
    assert sync.intraday("aaa") is None  # nothing stored yet, and the call did not wait
    _wait(sync)
    series = sync.intraday("aaa", "5m")
    assert series is not None
    assert [bar.close for bar in series.bars] == [1.5]
    assert (series.session_start, series.session_end) == (_START, _END)
