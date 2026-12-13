from sqlalchemy.orm import Session

from equicast.screener._db._models import _InstrumentTable
from equicast.screener._store._write._primary import _mark_primary

from ..conftest import instrument

RATES = {"USD": 1.0}


def _primary(session: Session) -> dict[str, bool]:
    session.expire_all()
    return {row.symbol: row.is_primary for row in session.query(_InstrumentTable)}


def _acme(symbol: str, exchange: str, volume: float, **values: object) -> _InstrumentTable:
    return instrument(
        symbol,
        name="Acme Corp",
        exchange=exchange,
        currency="USD",
        price=10.0,
        avg_volume=volume,
        market_cap_usd=1e9,
        **values,
    )


def test_the_listing_that_trades_most_is_main_and_the_other_a_copy(session: Session) -> None:
    session.add_all([_acme("ACME", "NYQ", 1e6), _acme("ACME.MX", "MEX", 10.0)])
    session.commit()

    copies = _mark_primary(session, RATES)

    assert copies == 1
    assert _primary(session) == {"ACME": True, "ACME.MX": False}


def test_companies_listed_once_are_all_main(session: Session) -> None:
    session.add_all(
        [
            instrument("ONE", name="One", exchange="NYQ", market_cap_usd=1e9),
            instrument("TWO", name="Two", exchange="NYQ", market_cap_usd=2e9),
        ]
    )
    session.commit()

    assert _mark_primary(session, RATES) == 0
    assert _primary(session) == {"ONE": True, "TWO": True}


def test_share_classes_on_one_exchange_are_all_kept(session: Session) -> None:
    session.add_all([_acme("ACME-A", "NYQ", 1e6), _acme("ACME-B", "NYQ", 10.0)])
    session.commit()

    assert _mark_primary(session, RATES) == 0


def test_earlier_marks_are_reset_before_marking_again(session: Session) -> None:
    session.add_all(
        [
            _acme("ACME", "NYQ", 1e6),
            instrument(
                "OLDCOPY", name="Solo", exchange="NYQ", market_cap_usd=1e9, is_primary=False
            ),
        ]
    )
    session.commit()

    _mark_primary(session, RATES)

    assert _primary(session)["OLDCOPY"] is True


def test_only_equities_with_a_market_cap_are_compared(session: Session) -> None:
    session.add_all(
        [
            _acme("ACME", "NYQ", 1e6),
            _acme("ACME.ETF", "MEX", 10.0, type="ETF"),
            instrument("ACME.NOCAP", name="Acme Corp", exchange="MEX", market_cap_usd=None),
        ]
    )
    session.commit()

    assert _mark_primary(session, RATES) == 0
    assert all(_primary(session).values())


def test_an_empty_store_has_no_copies(session: Session) -> None:
    assert _mark_primary(session, RATES) == 0
