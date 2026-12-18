from __future__ import annotations

from pathlib import Path

import pytest

from equicast.errors import (
    UnknownWatchlistError,
    ValidationError,
    WatchlistDefaultError,
    WatchlistExistsError,
    WatchlistPinLimitError,
)
from equicast.watchlists._store._store import _WatchlistStore


@pytest.fixture
def store(tmp_path: Path) -> _WatchlistStore:
    return _WatchlistStore(tmp_path / "test.db")


def test_the_default_list_exists_from_first_use(store: _WatchlistStore) -> None:
    (only,) = store._all(1)
    assert (only.name, only.is_default, only.item_count) == ("Watchlist", True, 0)


def test_names_are_unique_per_user_regardless_of_case(store: _WatchlistStore) -> None:
    store._create(1, "Tech")
    with pytest.raises(WatchlistExistsError):
        store._create(1, "TECH")
    assert store._create(2, "Tech").name == "Tech"


def test_another_user_cannot_see_a_list(store: _WatchlistStore) -> None:
    mine = store._create(1, "Tech")
    with pytest.raises(UnknownWatchlistError):
        store._get(2, mine.id)


def test_only_one_list_is_the_default(store: _WatchlistStore) -> None:
    tech = store._create(1, "Tech")
    store._make_default(1, tech.id)
    assert [w.name for w in store._all(1) if w.is_default] == ["Tech"]


def test_the_default_list_can_be_renamed_but_not_deleted(store: _WatchlistStore) -> None:
    default = store._all(1)[0]
    assert store._change(1, default.id, "Other").name == "Other"
    with pytest.raises(WatchlistDefaultError):
        store._remove(1, default.id)


def test_the_old_default_can_be_deleted_once_another_takes_over(store: _WatchlistStore) -> None:
    old = store._all(1)[0]
    tech = store._create(1, "Tech")
    store._make_default(1, tech.id)
    store._remove(1, old.id)
    assert [w.name for w in store._all(1)] == ["Tech"]


def test_lists_are_reordered_only_as_a_whole(store: _WatchlistStore) -> None:
    tech = store._create(1, "Tech")
    first = store._all(1)[0]
    assert [w.id for w in store._order(1, [tech.id, first.id])] == [tech.id, first.id]
    with pytest.raises(ValidationError):
        store._order(1, [tech.id])


def test_no_more_than_five_lists_can_be_pinned(store: _WatchlistStore) -> None:
    lists = [store._create(1, f"List {n}") for n in range(6)]
    # The default list is pinned as soon as it is created, so it holds one of the five places.
    for watchlist in lists[:4]:
        store._pin(1, watchlist.id)
    with pytest.raises(WatchlistPinLimitError):
        store._pin(1, lists[5].id)
    assert store._pin(1, lists[0].id).pinned
