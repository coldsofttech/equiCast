import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from equicast.market import Snapshot
from equicast.screener import ScreenerStore, ScreenerSync
from equicast.screener._models import Listing

NOON = datetime(2026, 11, 29, 12).timestamp()


class Clock:
    def __init__(self, now: float = NOON) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def store(tmp_path: Path) -> ScreenerStore:
    return ScreenerStore(tmp_path / "screener.db")


def stock(store: ScreenerStore, *symbols: str, now: float = NOON) -> None:
    """Add equities with a price and a market cap, so they are ready for lookups."""
    store._sync_listings([Listing(s, s, "EQUITY", "NMS", "us", "USD") for s in symbols])
    snapshots = [
        Snapshot(s, price=10.0, market_cap=1e9 - n, currency="USD") for n, s in enumerate(symbols)
    ]
    store._apply(list(symbols), snapshots, {"USD": 1.0}, now)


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
        self.store._counts()  # something else reopens the store, which makes the file afresh
        assert self.sync is not None
        self.restarted.append(self.sync.restart_if_recreated())
