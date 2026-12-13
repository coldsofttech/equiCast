from sqlalchemy.orm import Session

from equicast.screener._store._read._groups import _exchanges, _industries, _sectors


def test_exchanges_are_listed_largest_first_then_by_name(market: Session) -> None:
    assert _exchanges(market, "EQUITY") == [("NMS", 2), ("MEX", 1), ("XETRA", 1)]


def test_exchanges_can_be_limited_to_a_region(market: Session) -> None:
    assert _exchanges(market, "EQUITY", "US") == [("NMS", 2)]


def test_exchanges_of_another_type(market: Session) -> None:
    assert _exchanges(market, "ETF") == [("PCX", 1)]


def test_exchanges_skip_securities_without_figures_or_a_name(market: Session) -> None:
    found = dict(_exchanges(market, "EQUITY"))

    assert "" not in found
    assert found["NMS"] == 2  # NOPRICE is not counted


def test_sectors_count_securities_with_figures(market: Session) -> None:
    assert _sectors(market, "EQUITY") == [("Tech", 4)]


def test_sectors_of_a_type_without_any(market: Session) -> None:
    assert _sectors(market, "ETF") == []


def test_industries_are_sorted_by_name(market: Session) -> None:
    assert _industries(market, "EQUITY") == [("Hardware", 2), ("Software", 2)]


def test_industries_can_be_limited_to_a_sector(market: Session) -> None:
    assert _industries(market, "EQUITY", "Tech") == [("Hardware", 2), ("Software", 2)]
    assert _industries(market, "EQUITY", "Energy") == []
