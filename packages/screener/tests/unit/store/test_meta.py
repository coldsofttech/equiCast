from sqlalchemy import select
from sqlalchemy.orm import Session

from equicast_screener._db._models import _InstrumentTable
from equicast_screener._store._meta import _clear, _get_meta, _set_meta

from .conftest import instrument


def test_a_setting_never_stored_is_none(session: Session) -> None:
    assert _get_meta(session, "mode") is None


def test_a_stored_setting_is_read_back(session: Session) -> None:
    _set_meta(session, "mode", "daily")

    assert _get_meta(session, "mode") == "daily"


def test_storing_a_setting_again_replaces_it(session: Session) -> None:
    _set_meta(session, "mode", "daily")
    _set_meta(session, "mode", "weekly")

    assert _get_meta(session, "mode") == "weekly"


def test_settings_are_kept_apart(session: Session) -> None:
    _set_meta(session, "mode", "daily")
    _set_meta(session, "threads", "4")

    assert (_get_meta(session, "mode"), _get_meta(session, "threads")) == ("daily", "4")


def test_clear_forgets_the_securities_and_the_last_refresh_but_keeps_settings(
    session: Session,
) -> None:
    session.add_all([instrument("A"), instrument("B")])
    _set_meta(session, "last_completed", "123")
    _set_meta(session, "mode", "daily")
    session.commit()

    _clear(session)

    assert session.scalars(select(_InstrumentTable)).all() == []
    assert _get_meta(session, "last_completed") is None
    assert _get_meta(session, "mode") == "daily"


def test_clearing_an_empty_store_is_harmless(session: Session) -> None:
    _clear(session)

    assert _get_meta(session, "last_completed") is None
