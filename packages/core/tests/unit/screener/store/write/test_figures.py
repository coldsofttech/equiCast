from sqlalchemy.orm import Session

from equicast.market import Snapshot
from equicast.screener._db._models import _InstrumentTable
from equicast.screener._store._write._figures import _apply
from equicast.screener._sync._settings import MAX_MARKET_CAP_USD

from ..conftest import instrument

NOW = 1000.0


def _row(session: Session, symbol: str) -> _InstrumentTable:
    session.expire_all()
    row = session.get(_InstrumentTable, symbol)
    assert row is not None
    return row


def test_price_and_change_are_stored_and_a_failure_is_cleared(session: Session) -> None:
    session.add(instrument("AAPL", price=None, failed_at=5.0))
    session.commit()

    _apply(session, ["AAPL"], [Snapshot("AAPL", price=200.0, change_percent=1.5)], {}, NOW)

    row = _row(session, "AAPL")
    assert (row.price, row.change_percent, row.updated_at, row.failed_at) == (
        200.0,
        1.5,
        NOW,
        None,
    )


def test_symbols_the_vendor_did_not_return_are_noted_as_unknown(session: Session) -> None:
    session.add_all([instrument("AAPL"), instrument("GONE")])
    session.commit()

    _apply(session, ["AAPL", "GONE"], [Snapshot("AAPL", price=1.0)], {}, NOW)

    assert _row(session, "GONE").failed_at == NOW
    assert _row(session, "AAPL").failed_at is None


def test_the_vendors_symbol_matches_whatever_the_case(session: Session) -> None:
    session.add(instrument("AAPL"))
    session.commit()

    _apply(session, ["AAPL"], [Snapshot("aapl", price=3.0)], {}, NOW)

    row = _row(session, "AAPL")
    assert (row.price, row.failed_at) == (3.0, None)


def test_identity_is_stored_and_blank_values_leave_what_was_there(session: Session) -> None:
    session.add(instrument("AAPL", name="Old", sector="Tech"))
    session.commit()

    snapshot = Snapshot("AAPL", name="Apple", exchange="NMS", currency="USD", sector="")
    _apply(session, ["AAPL"], [snapshot], {}, NOW)

    row = _row(session, "AAPL")
    assert (row.name, row.exchange, row.currency, row.sector) == ("Apple", "NMS", "USD", "Tech")
    assert row.identity_at == NOW


def test_identity_is_only_refreshed_when_stale(session: Session) -> None:
    session.add_all(
        [
            instrument("FRESH", name="Old", identity_at=900.0),
            instrument("STALE", name="Old", identity_at=100.0),
            instrument("NEVER", name="Old", identity_at=None),
        ]
    )
    session.commit()
    found = [Snapshot(symbol, name="New") for symbol in ("FRESH", "STALE", "NEVER")]

    _apply(session, ["FRESH", "STALE", "NEVER"], found, {}, NOW, identity_before=500.0)

    assert _row(session, "FRESH").name == "Old"
    assert _row(session, "STALE").name == "New"
    assert _row(session, "NEVER").name == "New"


def test_a_stock_without_a_sector_gets_the_vendors_at_once(session: Session) -> None:
    session.add(instrument("AAPL", name="Old", sector="", identity_at=900.0))
    session.commit()

    snapshot = Snapshot("AAPL", name="New", sector="Tech")
    _apply(session, ["AAPL"], [snapshot], {}, NOW, identity_before=500.0)

    row = _row(session, "AAPL")
    assert (row.name, row.sector) == ("New", "Tech")


def test_fundamentals_are_stored_with_the_cap_in_dollars(session: Session) -> None:
    session.add(instrument("SAP"))
    session.commit()
    snapshot = Snapshot(
        "SAP",
        currency="EUR",
        price=100.0,
        market_cap=1e9,
        pe_ratio=20.0,
        dividend_yield=1.2,
        average_volume=1e6,
    )

    _apply(session, ["SAP"], [snapshot], {"EUR": 1.1}, NOW)

    row = _row(session, "SAP")
    assert row.market_cap == 1e9
    assert row.market_cap_usd == 1e9 * 1.1
    assert (row.pe_ratio, row.dividend_yield, row.avg_volume) == (20.0, 1.2, 1e6)
    assert row.fundamentals_at == NOW


def test_fundamentals_are_only_refreshed_when_stale(session: Session) -> None:
    session.add_all(
        [
            instrument("FRESH", pe_ratio=1.0, fundamentals_at=900.0),
            instrument("STALE", pe_ratio=1.0, fundamentals_at=100.0),
        ]
    )
    session.commit()
    found = [Snapshot("FRESH", price=2.0, pe_ratio=9.0), Snapshot("STALE", price=2.0, pe_ratio=9.0)]

    _apply(session, ["FRESH", "STALE"], found, {}, NOW, fundamentals_before=500.0)

    assert _row(session, "FRESH").pe_ratio == 1.0
    assert _row(session, "STALE").pe_ratio == 9.0
    assert _row(session, "FRESH").price == 2.0  # the price is always stored


def test_a_cap_without_a_rate_has_no_dollar_value(session: Session) -> None:
    session.add(instrument("X"))
    session.commit()

    _apply(session, ["X"], [Snapshot("X", currency="XYZ", market_cap=5e9)], {}, NOW)

    row = _row(session, "X")
    assert (row.market_cap, row.market_cap_usd) == (5e9, None)


def test_an_impossible_cap_is_kept_but_has_no_dollar_value(session: Session) -> None:
    session.add(instrument("X"))
    session.commit()
    snapshot = Snapshot("X", currency="USD", market_cap=MAX_MARKET_CAP_USD * 10)

    _apply(session, ["X"], [snapshot], {"USD": 1.0}, NOW)

    row = _row(session, "X")
    assert row.market_cap == MAX_MARKET_CAP_USD * 10
    assert row.market_cap_usd is None


def test_nothing_requested_changes_nothing(session: Session) -> None:
    _apply(session, [], [], {}, NOW)
