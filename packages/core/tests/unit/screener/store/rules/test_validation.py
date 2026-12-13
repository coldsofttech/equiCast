from typing import Any

import pytest

from equicast.errors._screener import (
    InvalidPageError,
    InvalidRangeError,
    InvalidScopeError,
    InvalidSortError,
    InvalidTypeError,
)
from equicast.screener._listings._catalog import _INSTRUMENT_TYPES
from equicast.screener._models import Scope, ScopeRule, ScreenFilter
from equicast.screener._store._rules._validation import _validate, _validate_scope
from equicast.screener._store._statements import SORTS
from equicast.screener._sync._settings import MAX_OFFSET, MAX_PAGE_SIZE


def test_default_screen_is_valid() -> None:
    _validate(ScreenFilter())


@pytest.mark.parametrize("instrument_type", sorted(_INSTRUMENT_TYPES))
def test_every_offered_type_is_valid(instrument_type: str) -> None:
    _validate(ScreenFilter(instrument_type=instrument_type))


@pytest.mark.parametrize("sort", list(SORTS))
def test_every_offered_sort_is_valid(sort: str) -> None:
    _validate(ScreenFilter(sort=sort))


def test_unknown_type_is_rejected_and_the_choices_listed() -> None:
    with pytest.raises(InvalidTypeError, match=r"type must be one of: .*EQUITY"):
        _validate(ScreenFilter(instrument_type="BOND"))


def test_unknown_sort_is_rejected_and_the_choices_listed() -> None:
    with pytest.raises(InvalidSortError, match="sort must be one of: market_cap"):
        _validate(ScreenFilter(sort="colour"))


@pytest.mark.parametrize("size", [1, MAX_PAGE_SIZE])
def test_page_sizes_at_the_edges_are_valid(size: int) -> None:
    _validate(ScreenFilter(size=size))


@pytest.mark.parametrize("size", [0, -1, MAX_PAGE_SIZE + 1])
def test_page_size_out_of_range_is_rejected(size: int) -> None:
    with pytest.raises(InvalidPageError, match="size must be between"):
        _validate(ScreenFilter(size=size))


@pytest.mark.parametrize("offset", [0, MAX_OFFSET])
def test_offsets_at_the_edges_are_valid(offset: int) -> None:
    _validate(ScreenFilter(offset=offset))


@pytest.mark.parametrize("offset", [-1, MAX_OFFSET + 1])
def test_offset_out_of_range_is_rejected(offset: int) -> None:
    with pytest.raises(InvalidPageError, match="offset must be between"):
        _validate(ScreenFilter(offset=offset))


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
        _validate(ScreenFilter(**criteria))


def test_equal_or_half_open_ranges_are_valid() -> None:
    _validate(ScreenFilter(price_min=1.0, price_max=1.0))
    _validate(ScreenFilter(price_min=5.0))
    _validate(ScreenFilter(change_max=-3.0))


def test_a_scope_of_known_fields_is_valid() -> None:
    rules = (ScopeRule("region", ("us",)), ScopeRule("tickers", ("AAPL",)))

    _validate_scope(Scope(rules=rules, limit=5))


def test_a_rule_with_an_unknown_field_is_refused() -> None:
    with pytest.raises(InvalidScopeError, match="field"):
        _validate_scope(Scope(rules=(ScopeRule("colour", ("red",)),)))


def test_a_rule_without_values_is_refused() -> None:
    with pytest.raises(InvalidScopeError, match="value"):
        _validate_scope(Scope(rules=(ScopeRule("region", ()),)))


def test_a_limit_below_one_is_refused() -> None:
    with pytest.raises(InvalidScopeError, match="limit"):
        _validate_scope(Scope(limit=0))
