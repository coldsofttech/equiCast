"""The checks a screen has to pass before it is run."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast_screener.models import Scope, ScreenFilter


def validate(criteria: ScreenFilter) -> None:
    from equicast_screener.errors import (
        InvalidPageError,
        InvalidRangeError,
        InvalidSortError,
        InvalidTypeError,
    )
    from equicast_screener.listings.catalog import INSTRUMENT_TYPES
    from equicast_screener.store.statements import SORTS
    from equicast_screener.sync.settings import MAX_OFFSET, MAX_PAGE_SIZE

    if criteria.instrument_type not in INSTRUMENT_TYPES:
        raise InvalidTypeError(f"type must be one of: {', '.join(sorted(INSTRUMENT_TYPES))}")
    if criteria.sort not in SORTS:
        raise InvalidSortError(f"sort must be one of: {', '.join(SORTS)}")
    if not 1 <= criteria.size <= MAX_PAGE_SIZE:
        raise InvalidPageError(f"size must be between 1 and {MAX_PAGE_SIZE}")
    if not 0 <= criteria.offset <= MAX_OFFSET:
        raise InvalidPageError(f"offset must be between 0 and {MAX_OFFSET}")
    for name, low, high in (
        ("market cap", criteria.market_cap_min, criteria.market_cap_max),
        ("price", criteria.price_min, criteria.price_max),
        ("change", criteria.change_min, criteria.change_max),
    ):
        if low is not None and high is not None and low > high:
            raise InvalidRangeError(f"{name} minimum must not exceed its maximum")
    if criteria.scope is not None:
        validate_scope(criteria.scope)


def validate_scope(scope: Scope) -> None:
    from equicast_screener.errors import InvalidScopeError
    from equicast_screener.models.scope import MAX_GROWTH_YEARS
    from equicast_screener.sync.settings import SCOPE_FIELDS

    for rule in scope.rules:
        if rule.field not in SCOPE_FIELDS:
            raise InvalidScopeError(f"a rule's field must be one of: {', '.join(SCOPE_FIELDS)}")
        if not rule.values:
            raise InvalidScopeError("a rule needs at least one value")
    if scope.limit is not None and scope.limit < 1:
        raise InvalidScopeError("the limit must be at least 1")
    if not 1 <= scope.growth_years <= MAX_GROWTH_YEARS:
        raise InvalidScopeError(f"the growth years must be from 1 to {MAX_GROWTH_YEARS}")
