from __future__ import annotations

from pathlib import Path

import pytest

from equicast.errors import UnknownWatchlistItemError, ValidationError
from equicast.watchlists._store._store import _WatchlistStore


@pytest.fixture
def store(tmp_path: Path) -> _WatchlistStore:
    return _WatchlistStore(tmp_path / "test.db")


def _symbols(store: _WatchlistStore, watchlist_id: int) -> list[str]:
    return [item.symbol for item in store._list_items(1, watchlist_id)]


def _default(store: _WatchlistStore) -> int:
    return store._all(1)[0].id


def test_symbols_go_to_the_default_list_with_the_price_then(store: _WatchlistStore) -> None:
    store._add_symbols(1, ["aapl"], price_of=lambda _: (10.0, "USD"))
    (item,) = store._list_items(1, _default(store))
    assert (item.symbol, item.added_price, item.added_currency) == ("AAPL", 10.0, "USD")


def test_a_symbol_already_there_is_skipped(store: _WatchlistStore) -> None:
    store._add_symbols(1, ["AAPL"])
    assert store._add_symbols(1, ["aapl", "MSFT"]) == {_default(store): ["AAPL"]}
    assert _symbols(store, _default(store)) == ["AAPL", "MSFT"]


def test_moving_leaves_a_skipped_symbol_in_the_source(store: _WatchlistStore) -> None:
    source, target = _default(store), store._create(1, "Tech").id
    store._add_symbols(1, ["AAPL", "MSFT"], [source])
    store._add_symbols(1, ["AAPL"], [target])
    assert store._send(1, source, target, ["AAPL", "MSFT"], move=True) == ["AAPL"]
    assert _symbols(store, source) == ["AAPL"]
    assert _symbols(store, target) == ["AAPL", "MSFT"]


def test_copying_keeps_the_note(store: _WatchlistStore) -> None:
    source, target = _default(store), store._create(1, "Tech").id
    store._add_symbols(1, ["AAPL"])
    store._set_note(1, source, "aapl", "Watch")
    store._send(1, source, target, ["AAPL"], move=False)
    assert store._list_items(1, target)[0].note == "Watch"
    assert _symbols(store, source) == ["AAPL"]


def test_removing_is_all_or_nothing(store: _WatchlistStore) -> None:
    store._add_symbols(1, ["AAPL"])
    with pytest.raises(UnknownWatchlistItemError):
        store._remove_symbols(1, _default(store), ["AAPL", "MSFT"])
    assert _symbols(store, _default(store)) == ["AAPL"]


def test_items_are_reordered_only_as_a_whole(store: _WatchlistStore) -> None:
    store._add_symbols(1, ["AAPL", "MSFT"])
    store._order_symbols(1, _default(store), ["msft", "aapl"])
    assert _symbols(store, _default(store)) == ["MSFT", "AAPL"]
    with pytest.raises(ValidationError):
        store._order_symbols(1, _default(store), ["AAPL"])
