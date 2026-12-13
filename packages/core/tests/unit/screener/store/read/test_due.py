from sqlalchemy.orm import Session

from equicast.screener._store._read._due import _due

from ..conftest import instrument


def _stocked(session: Session) -> Session:
    session.add_all(
        [
            instrument("NEW", updated_at=None),
            instrument("OLD", updated_at=10.0),
            instrument("FRESH", updated_at=100.0),
            instrument("FAILED", updated_at=None, failed_at=100.0),
            instrument("RETRY", updated_at=None, failed_at=1.0),
        ]
    )
    session.commit()
    return session


def test_never_fetched_come_first_then_the_oldest(session: Session) -> None:
    assert _due(_stocked(session), fresh_before=50, retry_before=50) == ["NEW", "RETRY", "OLD"]


def test_fresh_and_recently_failed_are_left_out(session: Session) -> None:
    symbols = _due(_stocked(session), fresh_before=50, retry_before=50)

    assert "FRESH" not in symbols
    assert "FAILED" not in symbols


def test_limit_caps_the_result(session: Session) -> None:
    assert _due(_stocked(session), 50, 50, limit=2) == ["NEW", "RETRY"]


def test_nothing_is_due_in_an_empty_store(session: Session) -> None:
    assert _due(session, 50, 50) == []
