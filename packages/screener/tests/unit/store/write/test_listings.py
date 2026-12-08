from sqlalchemy.orm import Session

from equicast_screener._db._models import _InstrumentTable
from equicast_screener._models import Listing
from equicast_screener._store._write._listings import _sync_listings

from ..conftest import instrument


def _row(session: Session, symbol: str) -> _InstrumentTable | None:
    session.expire_all()
    return session.get(_InstrumentTable, symbol)


def _symbols(session: Session) -> set[str]:
    session.expire_all()
    return {row.symbol for row in session.query(_InstrumentTable)}


def test_new_listings_are_added_without_figures(session: Session) -> None:
    count = _sync_listings(
        session,
        [Listing("AAPL", "Apple", "EQUITY", exchange="NMS", region="US", currency="USD")],
    )

    row = _row(session, "AAPL")
    assert count == 1
    assert row is not None
    assert (row.name, row.type, row.exchange, row.region, row.currency) == (
        "Apple",
        "EQUITY",
        "NMS",
        "US",
        "USD",
    )
    assert row.price is None


def test_a_known_listing_keeps_its_figures_but_takes_the_new_type_and_region(
    session: Session,
) -> None:
    session.add(instrument("AAPL", price=5.0, region="US"))
    session.commit()

    _sync_listings(session, [Listing("AAPL", "Apple", "ETF", region="GB")])

    row = _row(session, "AAPL")
    assert row is not None
    assert (row.price, row.type, row.region) == (5.0, "ETF", "GB")


def test_listings_no_longer_shipped_are_removed(session: Session) -> None:
    session.add_all([instrument("OLD"), instrument("KEEP")])
    session.commit()

    count = _sync_listings(session, [Listing("KEEP", "Keep", "EQUITY"), Listing("NEW", "N", "ETF")])

    assert count == 2
    assert _symbols(session) == {"KEEP", "NEW"}


def test_an_empty_listing_clears_the_store(session: Session) -> None:
    session.add(instrument("OLD"))
    session.commit()

    assert _sync_listings(session, []) == 0
    assert _symbols(session) == set()


def test_the_listings_name_is_used_until_the_vendor_has_named_the_row(session: Session) -> None:
    session.add(instrument("AAPL", name="Old name", identity_at=None))
    session.commit()

    _sync_listings(session, [Listing("AAPL", "Listing name", "EQUITY")])

    row = _row(session, "AAPL")
    assert row is not None
    assert row.name == "Listing name"


def test_the_vendors_name_is_kept_once_given(session: Session) -> None:
    session.add(instrument("AAPL", name="Vendor name", exchange="NMS", identity_at=10.0))
    session.commit()

    _sync_listings(session, [Listing("AAPL", "Listing name", "EQUITY", exchange="OTHER")])

    row = _row(session, "AAPL")
    assert row is not None
    assert (row.name, row.exchange) == ("Vendor name", "NMS")


def test_a_blank_listing_value_does_not_replace_the_stored_one(session: Session) -> None:
    session.add(instrument("AAPL", name="Stored", exchange="NMS", identity_at=None))
    session.commit()

    _sync_listings(session, [Listing("AAPL", "", "EQUITY", exchange="")])

    row = _row(session, "AAPL")
    assert row is not None
    assert (row.name, row.exchange) == ("Stored", "NMS")


def test_syncing_twice_is_the_same_as_once(session: Session) -> None:
    listings = [Listing("AAPL", "Apple", "EQUITY"), Listing("MSFT", "Microsoft", "EQUITY")]

    assert _sync_listings(session, listings) == 2
    assert _sync_listings(session, listings) == 2
