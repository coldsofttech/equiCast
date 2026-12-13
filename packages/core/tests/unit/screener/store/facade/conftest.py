from pathlib import Path

import pytest

from equicast.market import Snapshot
from equicast.screener._models import Listing
from equicast.screener._store import ScreenerStore


@pytest.fixture
def store(tmp_path: Path) -> ScreenerStore:
    return ScreenerStore(tmp_path / "cache" / "screener.db")


@pytest.fixture
def stocked(store: ScreenerStore) -> ScreenerStore:
    store._sync_listings(
        [
            Listing("AAPL", "Apple Inc.", "EQUITY", exchange="NMS", region="US", currency="USD"),
            Listing("MSFT", "Microsoft", "EQUITY", exchange="NMS", region="US", currency="USD"),
            Listing("SPY", "S&P 500 ETF", "ETF", exchange="PCX", region="US", currency="USD"),
        ]
    )
    store._apply(
        ["AAPL", "MSFT", "SPY"],
        [
            Snapshot("AAPL", price=200.0, market_cap=3e12, currency="USD", sector="Tech"),
            Snapshot("MSFT", price=400.0, market_cap=3.1e12, currency="USD", sector="Tech"),
            Snapshot("SPY", price=500.0, currency="USD"),
        ],
        {"USD": 1.0},
        now=100.0,
    )
    return store
