import pytest

from equicast.errors._screener import (
    ScreenerInputError,
)
from equicast.screener._models import Listing, ScreenFilter
from equicast.screener._store import ScreenerStore


def test_counts_distinguish_all_from_those_with_figures(store: ScreenerStore) -> None:
    store._sync_listings([Listing("NEW", "New", "EQUITY")])

    assert store._counts() == (1, 0)


def test_counts_of_a_filled_store(stocked: ScreenerStore) -> None:
    assert stocked._counts() == (3, 3)


def test_query_returns_a_page(stocked: ScreenerStore) -> None:
    page = stocked.query(ScreenFilter())

    assert [row.symbol for row in page.rows] == ["MSFT", "AAPL"]
    assert page.total == 2


def test_query_rejects_an_invalid_screen(stocked: ScreenerStore) -> None:
    with pytest.raises(ScreenerInputError):
        stocked.query(ScreenFilter(size=0))


def test_search_finds_by_symbol_or_name(stocked: ScreenerStore) -> None:
    assert [row.symbol for row in stocked.search("micro", 5)] == ["MSFT"]


def test_due_lists_symbols_not_fetched_since_the_cutoff(stocked: ScreenerStore) -> None:
    assert stocked._due(fresh_before=200.0, retry_before=0.0) == ["AAPL", "MSFT", "SPY"]
    assert stocked._due(fresh_before=200.0, retry_before=0.0, limit=1) == ["AAPL"]
    assert stocked._due(fresh_before=50.0, retry_before=0.0) == []
