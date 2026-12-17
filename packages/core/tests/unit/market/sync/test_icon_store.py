"""The website of a symbol, which its icon comes from, is read from the market database."""

from pathlib import Path

import pytest

from equicast.market._db import _MarketDatabase
from equicast.market._models import InstrumentDetails
from equicast.market._store import _MarketStore
from equicast.market._sync._datasets import _info_of


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market.db"))


def _instrument(store: _MarketStore, symbol: str, website: str) -> None:
    _info_of(store)._instruments._put(symbol, InstrumentDetails(symbol, website=website))


def test_a_symbol_with_a_stored_website_gives_it_before_any_icon_is_stored(
    store: _MarketStore,
) -> None:
    _instrument(store, "AAPL", "https://www.apple.com")
    assert store._icon_sites(["AAPL"]) == {"AAPL": "https://www.apple.com"}


def test_a_symbol_without_a_website_or_instrument_is_left_out(store: _MarketStore) -> None:
    _instrument(store, "AAPL", "https://www.apple.com")
    _instrument(store, "NOSITE", "")
    assert store._icon_sites(["AAPL", "NOSITE", "UNKNOWN"]) == {"AAPL": "https://www.apple.com"}


def test_symbols_on_one_domain_each_give_the_website(store: _MarketStore) -> None:
    _instrument(store, "GOOG", "https://abc.xyz")
    _instrument(store, "GOOGL", "https://abc.xyz")
    assert set(store._icon_sites(["GOOG", "GOOGL"])) == {"GOOG", "GOOGL"}
