from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

import equicast.screener
from equicast.errors._screener import InvalidSortError
from equicast.screener import INSTRUMENT_TYPES, SORT_FIELDS, ScreenerStore, ScreenFilter

if TYPE_CHECKING:
    from pathlib import Path


def test_the_sort_fields_are_the_ones_the_store_sorts_by() -> None:
    from equicast.screener._store._statements import SORTS

    assert tuple(SORTS) == SORT_FIELDS
    assert "market_cap" in SORT_FIELDS


def test_every_sort_field_is_accepted_by_a_screen(tmp_path: Path) -> None:
    store = ScreenerStore(tmp_path / "screener.db")

    for field in SORT_FIELDS:
        store.query(ScreenFilter(sort=field))


def test_a_field_that_is_not_listed_is_refused(tmp_path: Path) -> None:
    store = ScreenerStore(tmp_path / "screener.db")

    with pytest.raises(InvalidSortError):
        store.query(ScreenFilter(sort="colour"))


def test_it_is_a_public_name() -> None:
    assert {"SORT_FIELDS", "INSTRUMENT_TYPES"} <= set(equicast.screener.__all__)


def test_every_instrument_type_is_accepted_by_a_screen(tmp_path: Path) -> None:
    store = ScreenerStore(tmp_path / "screener.db")

    for kind in INSTRUMENT_TYPES:
        store.query(ScreenFilter(instrument_type=kind))


def test_the_instrument_types_are_in_a_fixed_order() -> None:
    assert INSTRUMENT_TYPES[:3] == ("EQUITY", "ETF", "MUTUALFUND")
    assert len(set(INSTRUMENT_TYPES)) == len(INSTRUMENT_TYPES)
