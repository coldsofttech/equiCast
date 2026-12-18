"""The sync makes way for an open search."""

import threading
from pathlib import Path

import pytest

from equicast.market import MarketSync
from equicast.market._db import _MarketDatabase
from equicast.market._store import _MarketStore


@pytest.fixture
def sync(tmp_path: Path) -> MarketSync:
    store = _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))
    return MarketSync(store, object(), lambda: [])


def test_one_thread_is_left_free_while_searching(sync: MarketSync) -> None:
    sync.set_threads(2)
    stage = ("price",)
    before = sync._workers(stage)
    sync.hold_for_search()
    assert sync._workers(stage) == max(1, before - 1)


def test_a_single_thread_waits_until_the_search_is_over(
    sync: MarketSync, monkeypatch: pytest.MonkeyPatch
) -> None:
    sync.set_threads(1)
    sync.hold_for_search()
    waits: list[float] = []

    def wait(timeout: float | None = None) -> bool:
        waits.append(timeout or 0)
        sync._search_until = 0.0
        return False

    stop = type("Stop", (), {"wait": staticmethod(wait), "is_set": lambda self: False})
    monkeypatch.setattr(sync, "_stop", stop())
    sync._wait_for_search()
    assert waits == [0.25]


def test_nothing_waits_without_a_search(sync: MarketSync) -> None:
    sync.set_threads(1)
    sync._stop = threading.Event()
    sync._wait_for_search()
