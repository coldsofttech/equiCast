from __future__ import annotations

from pathlib import Path

import pytest
from equicast_market import MarketDataError, Snapshot
from equicast_screener import Listing, ScreenerStore, ScreenerSync

from equicast.market import MarketSearch

LISTINGS = [Listing("VWRL.L", "Vanguard FTSE All-World UCITS ETF", "ETF", "LSE", "gb", "GBP")]
QUOTES = {"VWRL.L": Snapshot("VWRL.L", currency="GBP", price=130.0, change_percent=0.2)}


def _quotes(symbols: list[str]) -> list[Snapshot]:
    return [QUOTES[symbol] for symbol in symbols if symbol in QUOTES]


@pytest.fixture
def store(tmp_path: Path) -> ScreenerStore:
    return ScreenerStore(tmp_path / "screener.db")


class _Silent:
    def search(self, query: str, limit: int) -> list[object]:
        return []


class _Broken:
    def search(self, query: str, limit: int) -> list[object]:
        raise MarketDataError("offline")


def test_a_search_the_vendor_cannot_answer_falls_back_to_the_local_data(
    store: ScreenerStore,
) -> None:
    ScreenerSync(store, _quotes, lambda: LISTINGS).run()

    for vendor in (_Silent(), _Broken()):
        found = MarketSearch(vendor, store).search("vanguard")  # type: ignore[arg-type]
        assert [(i.symbol, i.instrument_type) for i in found] == [("VWRL.L", "ETF")]


def test_a_vendor_failure_with_nothing_local_is_still_raised(store: ScreenerStore) -> None:
    with pytest.raises(MarketDataError):
        MarketSearch(_Broken(), store).search("vanguard")  # type: ignore[arg-type]
