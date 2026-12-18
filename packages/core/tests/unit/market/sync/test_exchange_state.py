"""One vendor answer about whether a market is open serves every symbol on its exchange."""

from pathlib import Path
from typing import Any

import pytest

from equicast.market._db import _MarketDatabase
from equicast.market._store import _MarketStore
from equicast.market._sync import _exchange_state
from equicast.market._sync._exchange_state import _fetch_market_state


class _Vendor:
    def __init__(self) -> None:
        self.asked: list[str] = []

    def market_open(self, symbol: str) -> Any:
        self.asked.append(symbol)
        return True


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    _exchange_state._SEEN.clear()
    return _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))


def _known(store: _MarketStore, symbol: str, exchange: str) -> None:
    from equicast.market._info import _InfoStore
    from equicast.market._models import InstrumentDetails
    from equicast.market._settings import CacheTtls

    info = _InfoStore(store._database, CacheTtls())
    info._instruments._put(symbol, InstrumentDetails(symbol=symbol, exchange=exchange))


def test_symbols_on_one_exchange_share_one_vendor_answer(store: _MarketStore) -> None:
    vendor = _Vendor()
    for symbol in ("AAA", "BBB"):
        _known(store, symbol, "NMS")
    assert _fetch_market_state(vendor, "AAA", store) is True  # type: ignore[arg-type]
    assert _fetch_market_state(vendor, "BBB", store) is True  # type: ignore[arg-type]
    assert vendor.asked == ["AAA"]


def test_another_exchange_is_asked_about_separately(store: _MarketStore) -> None:
    vendor = _Vendor()
    _known(store, "AAA", "NMS")
    _known(store, "BBB", "LSE")
    _fetch_market_state(vendor, "AAA", store)  # type: ignore[arg-type]
    _fetch_market_state(vendor, "BBB", store)  # type: ignore[arg-type]
    assert vendor.asked == ["AAA", "BBB"]


def test_a_symbol_with_no_stored_exchange_is_asked_on_its_own(store: _MarketStore) -> None:
    vendor = _Vendor()
    _fetch_market_state(vendor, "AAA", store)  # type: ignore[arg-type]
    _fetch_market_state(vendor, "BBB", store)  # type: ignore[arg-type]
    assert vendor.asked == ["AAA", "BBB"]
