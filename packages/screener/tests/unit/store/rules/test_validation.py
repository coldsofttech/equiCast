from typing import Any

import pytest

from equicast_screener.errors import (
    InvalidPageError,
    InvalidRangeError,
    InvalidSortError,
    InvalidTypeError,
)
from equicast_screener.listings.catalog import INSTRUMENT_TYPES
from equicast_screener.models import ScreenFilter
from equicast_screener.store.rules.validation import validate
from equicast_screener.store.statements import SORTS
from equicast_screener.sync.settings import MAX_OFFSET, MAX_PAGE_SIZE


def test_default_screen_is_valid() -> None:
    validate(ScreenFilter())


@pytest.mark.parametrize("instrument_type", sorted(INSTRUMENT_TYPES))
def test_every_offered_type_is_valid(instrument_type: str) -> None:
    validate(ScreenFilter(instrument_type=instrument_type))


@pytest.mark.parametrize("sort", list(SORTS))
def test_every_offered_sort_is_valid(sort: str) -> None:
    validate(ScreenFilter(sort=sort))


def test_unknown_type_is_rejected_and_the_choices_listed() -> None:
    with pytest.raises(InvalidTypeError, match=r"type must be one of: .*EQUITY"):
        validate(ScreenFilter(instrument_type="BOND"))


def test_unknown_sort_is_rejected_and_the_choices_listed() -> None:
    with pytest.raises(InvalidSortError, match="sort must be one of: market_cap"):
        validate(ScreenFilter(sort="colour"))


@pytest.mark.parametrize("size", [1, MAX_PAGE_SIZE])
def test_page_sizes_at_the_edges_are_valid(size: int) -> None:
    validate(ScreenFilter(size=size))


@pytest.mark.parametrize("size", [0, -1, MAX_PAGE_SIZE + 1])
def test_page_size_out_of_range_is_rejected(size: int) -> None:
    with pytest.raises(InvalidPageError, match="size must be between"):
        validate(ScreenFilter(size=size))


@pytest.mark.parametrize("offset", [0, MAX_OFFSET])
def test_offsets_at_the_edges_are_valid(offset: int) -> None:
    validate(ScreenFilter(offset=offset))


@pytest.mark.parametrize("offset", [-1, MAX_OFFSET + 1])
def test_offset_out_of_range_is_rejected(offset: int) -> None:
    with pytest.raises(InvalidPageError, match="offset must be between"):
        validate(ScreenFilter(offset=offset))


@pytest.mark.parametrize(
    ("name", "criteria"),
    [
        ("market cap", {"market_cap_min": 2.0, "market_cap_max": 1.0}),
        ("price", {"price_min": 2.0, "price_max": 1.0}),
        ("change", {"change_min": 2.0, "change_max": 1.0}),
    ],
)
def test_reversed_range_is_rejected(name: str, criteria: dict[str, Any]) -> None:
    with pytest.raises(InvalidRangeError, match=f"{name} minimum must not exceed"):
        validate(ScreenFilter(**criteria))


def test_equal_or_half_open_ranges_are_valid() -> None:
    validate(ScreenFilter(price_min=1.0, price_max=1.0))
    validate(ScreenFilter(price_min=5.0))
    validate(ScreenFilter(change_max=-3.0))
