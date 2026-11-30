from sqlalchemy import select
from sqlalchemy.orm import Session

from equicast_screener.db.models import InstrumentTable
from equicast_screener.store.meta import clear, get_meta, set_meta

from .conftest import instrument


def test_a_setting_never_stored_is_none(session: Session) -> None:
    assert get_meta(session, "mode") is None


def test_a_stored_setting_is_read_back(session: Session) -> None:
    set_meta(session, "mode", "daily")

    assert get_meta(session, "mode") == "daily"


def test_storing_a_setting_again_replaces_it(session: Session) -> None:
    set_meta(session, "mode", "daily")
    set_meta(session, "mode", "weekly")

    assert get_meta(session, "mode") == "weekly"


def test_settings_are_kept_apart(session: Session) -> None:
    set_meta(session, "mode", "daily")
    set_meta(session, "threads", "4")

    assert (get_meta(session, "mode"), get_meta(session, "threads")) == ("daily", "4")


def test_clear_forgets_the_securities_and_the_last_refresh_but_keeps_settings(
    session: Session,
) -> None:
    session.add_all([instrument("A"), instrument("B")])
    set_meta(session, "last_completed", "123")
    set_meta(session, "mode", "daily")
    session.commit()

    clear(session)

    assert session.scalars(select(InstrumentTable)).all() == []
    assert get_meta(session, "last_completed") is None
    assert get_meta(session, "mode") == "daily"


def test_clearing_an_empty_store_is_harmless(session: Session) -> None:
    clear(session)

    assert get_meta(session, "last_completed") is None
