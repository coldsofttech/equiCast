from pathlib import Path

import pytest

from equicast.market import MarketSync
from equicast.market._db import _MarketDatabase
from equicast.market._store import _MarketStore


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))


def _sync(store: _MarketStore) -> MarketSync:
    return MarketSync(store, object(), lambda: [], lambda: set())


def test_a_symbol_is_pending_until_its_full_history_is_stored(store: _MarketStore) -> None:
    sync = _sync(store)
    assert sync.history_pending(["aaa", "bbb"]) == {"AAA", "BBB"}
    store._succeeded("AAA", "bars_recent", "2099-01-01T00:00:00+00:00")
    assert sync.history_pending(["aaa"]) == {"AAA"}  # the recent bars are not the whole history
    store._succeeded("AAA", "bars_full", "2099-01-01T00:00:00+00:00")
    assert sync.history_pending(["aaa", "bbb"]) == {"BBB"}
