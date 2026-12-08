from pathlib import Path

from equicast_market import Snapshot

from equicast_screener._models import Listing
from equicast_screener._store import ScreenerStore


def test_the_store_combines_writing_reading_grouping_and_maintenance(tmp_path: Path) -> None:
    store = ScreenerStore(tmp_path / "screener.db")
    store._sync_listings([Listing("A", "A", "EQUITY")])
    store._apply(["A"], [Snapshot("A", price=1.0, currency="USD", sector="Tech")], {}, now=1.0)

    assert store._counts() == (1, 1)
    assert store.sectors("EQUITY") == [("Tech", 1)]
    store.clear()
    assert store._counts() == (0, 0)
