import pytest

from equicast_screener._errors import (
    InvalidScopeError,
)
from equicast_screener._models import Scope, ScopeRule
from equicast_screener._store import ScreenerStore


def test_groups(stocked: ScreenerStore) -> None:
    assert stocked.exchanges("EQUITY") == [("NMS", 2)]
    assert stocked.exchanges("EQUITY", "DE") == []
    assert stocked.sectors("EQUITY") == [("Tech", 2)]
    assert stocked.industries("EQUITY", "Tech") == []


def test_a_scope_is_checked_before_it_is_used(stocked: ScreenerStore) -> None:
    bad = Scope(rules=(ScopeRule("colour", ("red",)),))

    with pytest.raises(InvalidScopeError):
        stocked._scope_symbols(bad)
    with pytest.raises(InvalidScopeError):
        stocked.scope_impact(bad)


def test_the_store_reports_what_a_scope_covers(stocked: ScreenerStore) -> None:
    scope = Scope(rules=(ScopeRule("type", ("ETF",)),))

    assert stocked._scope_symbols(scope) == {"SPY"}
    assert stocked._scope_symbols(Scope(everything=True)) is None
    assert stocked.scope_impact(scope).in_scope == 1
    assert stocked.scope_options().fields["type"] == (("EQUITY", 2), ("ETF", 1))
    assert stocked._regions() == {"US"}
    assert stocked._growth_count() == 0
