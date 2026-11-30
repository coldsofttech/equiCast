from datetime import datetime
from pathlib import Path

import pytest
from equicast_market import Snapshot

from equicast_screener import ScreenerStore
from equicast_screener.models import Listing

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
    store.sync_listings([Listing(s, s, "EQUITY", "NMS", "us", "USD") for s in symbols])
    snapshots = [
        Snapshot(s, price=10.0, market_cap=1e9 - n, currency="USD") for n, s in enumerate(symbols)
    ]
    store.apply(list(symbols), snapshots, {"USD": 1.0}, now)
