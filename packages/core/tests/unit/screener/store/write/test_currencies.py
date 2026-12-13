from sqlalchemy.orm import Session

from equicast.screener._db._models import _InstrumentTable
from equicast.screener._store._write._currencies import (
    _convert_missing,
    _currencies,
    _unconverted_currencies,
)
from equicast.screener._sync._settings import MAX_MARKET_CAP_USD

from ..conftest import instrument


def _usd(session: Session, symbol: str) -> float | None:
    session.expire_all()
    row = session.get(_InstrumentTable, symbol)
    assert row is not None
    return row.market_cap_usd


def test_currencies_lists_each_one_once_without_blanks(session: Session) -> None:
    session.add_all(
        [
            instrument("A", currency="USD"),
            instrument("B", currency="USD"),
            instrument("C", currency="EUR"),
            instrument("D", currency=""),
        ]
    )
    session.commit()

    assert _currencies(session) == {"USD", "EUR"}


def test_unconverted_currencies_are_those_with_a_cap_but_no_dollar_cap(session: Session) -> None:
    session.add_all(
        [
            instrument("A", currency="EUR", market_cap=5.0, market_cap_usd=None),
            instrument("B", currency="USD", market_cap=5.0, market_cap_usd=5.0),
            instrument("C", currency="GBP", market_cap=None),
            instrument("D", currency="", market_cap=5.0, market_cap_usd=None),
        ]
    )
    session.commit()

    assert _unconverted_currencies(session) == {"EUR"}


def test_convert_missing_fills_in_the_dollar_cap(session: Session) -> None:
    session.add(instrument("A", currency="EUR", market_cap=100.0))
    session.commit()

    _convert_missing(session, {"EUR": 1.1})

    assert _usd(session, "A") == 100.0 * 1.1


def test_convert_missing_leaves_other_rows_alone(session: Session) -> None:
    session.add_all(
        [
            instrument("DONE", currency="EUR", market_cap=100.0, market_cap_usd=1.0),
            instrument("NOCAP", currency="EUR", market_cap=None),
            instrument("NORATE", currency="XYZ", market_cap=100.0),
        ]
    )
    session.commit()

    _convert_missing(session, {"EUR": 1.1})

    assert _usd(session, "DONE") == 1.0
    assert _usd(session, "NOCAP") is None
    assert _usd(session, "NORATE") is None


def test_convert_missing_skips_a_cap_larger_than_any_company(session: Session) -> None:
    session.add(instrument("BIG", currency="USD", market_cap=MAX_MARKET_CAP_USD * 2))
    session.commit()

    _convert_missing(session, {"USD": 1.0})

    assert _usd(session, "BIG") is None


def test_convert_missing_skips_a_cap_far_above_what_trades(session: Session) -> None:
    session.add_all(
        [
            instrument("THIN", currency="USD", market_cap=1e12, price=1.0, avg_volume=1.0),
            instrument("LIQUID", currency="USD", market_cap=1e12, price=1.0, avg_volume=1e9),
            instrument("UNKNOWN", currency="USD", market_cap=1e12, price=None, avg_volume=None),
        ]
    )
    session.commit()

    _convert_missing(session, {"USD": 1.0})

    assert _usd(session, "THIN") is None
    assert _usd(session, "LIQUID") == 1e12
    assert _usd(session, "UNKNOWN") == 1e12


def test_convert_missing_counts_minor_currency_prices_in_the_main_unit(session: Session) -> None:
    session.add_all(
        [
            instrument("PENCE", currency="GBp", market_cap=1e12, price=50_000.0, avg_volume=1.0),
            instrument("POUNDS", currency="GBP", market_cap=1e12, price=50_000.0, avg_volume=1.0),
        ]
    )
    session.commit()

    _convert_missing(session, {"GBp": 1.0, "GBP": 1.0})

    assert _usd(session, "PENCE") is None
    assert _usd(session, "POUNDS") == 1e12


def test_convert_missing_with_no_rates_does_nothing(session: Session) -> None:
    session.add(instrument("A", currency="EUR", market_cap=100.0))
    session.commit()

    _convert_missing(session, {})

    assert _usd(session, "A") is None
