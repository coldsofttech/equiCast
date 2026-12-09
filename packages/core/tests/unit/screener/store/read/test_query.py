import pytest
from sqlalchemy.orm import Session

from equicast.errors._screener import (
    InvalidPageError,
    InvalidRangeError,
    InvalidSortError,
    InvalidTypeError,
)
from equicast.screener._models import Scope, ScopeRule, ScreenFilter
from equicast.screener._store._read._query import _query, _search


def _symbols(db: Session, **criteria: object) -> list[str]:
    return [row.symbol for row in _query(db, ScreenFilter(**criteria)).rows]  # type: ignore[arg-type]


def test_default_screen_lists_priced_primary_equities_by_market_cap(market: Session) -> None:
    page = _query(market, ScreenFilter())

    assert [row.symbol for row in page.rows] == ["MSFT", "AAPL", "SAP", "BLANK"]
    assert page.total == 4


def test_rows_carry_the_stored_figures(market: Session) -> None:
    row = _query(market, ScreenFilter(text="AAPL")).rows[0]

    assert (row.name, row.instrument_type, row.exchange, row.region) == (
        "Apple Inc.",
        "EQUITY",
        "NMS",
        "US",
    )
    assert (row.price, row.change_percent, row.market_cap_usd) == (200.0, 1.0, 3e12)
    assert row.trend == pytest.approx((1.0, 2.5, 3.0), abs=1e-4)


def test_other_types_are_screened_separately(market: Session) -> None:
    assert _symbols(market, instrument_type="ETF") == ["SPY"]


def test_duplicates_are_hidden_unless_asked_for(market: Session) -> None:
    assert "AAPL.MX" not in _symbols(market)
    assert "AAPL.MX" in _symbols(market, include_duplicates=True)


@pytest.mark.parametrize(
    ("criteria", "expected"),
    [
        ({"region": "DE"}, ["SAP"]),
        ({"exchange": "NMS"}, ["MSFT", "AAPL"]),
        ({"sector": "Tech"}, ["MSFT", "AAPL", "SAP"]),
        ({"industry": "Software"}, ["MSFT", "SAP"]),
        ({"text": "micro"}, ["MSFT"]),
        ({"text": "AAP"}, ["AAPL"]),
        ({"market_cap_min": 3.05e12}, ["MSFT"]),
        ({"market_cap_max": 1e12}, ["SAP"]),
        ({"price_min": 300}, ["MSFT"]),
        ({"price_max": 150}, ["SAP", "BLANK"]),
        ({"pe_max": 32}, ["AAPL"]),
        ({"dividend_yield_min": 0.8}, ["MSFT", "SAP"]),
        ({"cagr_min": 10}, ["MSFT", "AAPL"]),
        ({"change_min": 0.5}, ["AAPL", "SAP"]),
        ({"change_max": 0}, ["MSFT"]),
    ],
)
def test_filters(market: Session, criteria: dict[str, object], expected: list[str]) -> None:
    assert _symbols(market, **criteria) == expected


def test_text_wildcards_are_matched_literally(market: Session) -> None:
    assert _symbols(market, text="%") == []
    assert _symbols(market, text="_") == []


def test_sorting_and_direction(market: Session) -> None:
    assert _symbols(market, sort="symbol", ascending=True) == ["AAPL", "BLANK", "MSFT", "SAP"]
    assert _symbols(market, sort="price") == ["MSFT", "AAPL", "SAP", "BLANK"]


def test_paging_reports_the_total_of_all_matches(market: Session) -> None:
    page = _query(market, ScreenFilter(size=2, offset=1))

    assert [row.symbol for row in page.rows] == ["AAPL", "SAP"]
    assert page.total == 4


def test_a_scope_lists_only_its_securities_and_counts_them(market: Session) -> None:
    scope = Scope(rules=(ScopeRule("sector", ("Tech",)),), limit=2)

    page = _query(market, ScreenFilter(scope=scope, size=1))

    assert [row.symbol for row in page.rows] == ["MSFT"]
    assert page.total == 2


def test_everything_is_the_same_as_no_scope(market: Session) -> None:
    assert _symbols(market, scope=Scope(everything=True)) == _symbols(market)


def test_a_scope_with_nothing_ready_in_it_is_not_applied(market: Session) -> None:
    nothing = Scope(rules=(ScopeRule("region", ("zz",)),))

    assert _symbols(market, scope=nothing) == _symbols(market)


def test_an_invalid_scope_is_rejected(market: Session) -> None:
    from equicast.errors._screener import InvalidScopeError

    with pytest.raises(InvalidScopeError):
        _query(market, ScreenFilter(scope=Scope(rules=(ScopeRule("colour", ("red",)),))))


def test_empty_result(market: Session) -> None:
    page = _query(market, ScreenFilter(region="ZZ"))

    assert page.rows == ()
    assert page.total == 0


@pytest.mark.parametrize(
    ("criteria", "error"),
    [
        ({"instrument_type": "BOND"}, InvalidTypeError),
        ({"sort": "colour"}, InvalidSortError),
        ({"size": 0}, InvalidPageError),
        ({"offset": -1}, InvalidPageError),
        ({"price_min": 10, "price_max": 5}, InvalidRangeError),
    ],
)
def test_invalid_screens_are_rejected(
    market: Session, criteria: dict[str, object], error: type[Exception]
) -> None:
    with pytest.raises(error):
        _query(market, ScreenFilter(**criteria))  # type: ignore[arg-type]


def test_search_ignores_blank_text(market: Session) -> None:
    assert _search(market, "   ", 10) == []


def test_search_matches_symbol_or_name(market: Session) -> None:
    assert {row.symbol for row in _search(market, "micro", 10)} == {"MSFT"}
    assert {row.symbol for row in _search(market, "sap", 10)} == {"SAP"}


def test_search_puts_an_exact_symbol_first_whatever_the_case(market: Session) -> None:
    assert [row.symbol for row in _search(market, "aapl", 10)] == ["AAPL", "AAPL.MX"]


def test_search_ranks_larger_companies_first_and_includes_duplicates(market: Session) -> None:
    assert [row.symbol for row in _search(market, "apple", 10)] == ["AAPL", "AAPL.MX"]


def test_search_respects_the_limit(market: Session) -> None:
    assert len(_search(market, "a", 2)) == 2


def test_search_treats_wildcards_literally(market: Session) -> None:
    assert _search(market, "%", 10) == []
