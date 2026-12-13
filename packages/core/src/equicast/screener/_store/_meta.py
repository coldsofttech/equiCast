"""The Screener's settings and what is forgotten when it is cleared."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def _get_meta(db: Session, key: str) -> str | None:
    """Return a stored setting or timestamp, or ``None`` if it was never set."""
    from sqlalchemy import select

    from equicast.screener._db._models import _MetaTable

    return db.scalar(select(_MetaTable.value).where(_MetaTable.key == key))


def _set_meta(db: Session, key: str, value: str) -> None:
    """Store a setting or timestamp."""
    from sqlalchemy.dialects.sqlite import insert

    from equicast.screener._db._models import _MetaTable

    statement = insert(_MetaTable).values(key=key, value=value)
    db.execute(
        statement.on_conflict_do_update(
            index_elements=[_MetaTable.key], set_={"value": statement.excluded.value}
        )
    )


def _clear(db: Session) -> None:
    """Forget every security and when the last refresh finished, keeping the settings."""
    from sqlalchemy import delete

    from equicast.screener._db._models import _MetaTable
    from equicast.screener._store._statements import _delete_instruments

    db.execute(_delete_instruments())
    db.execute(delete(_MetaTable).where(_MetaTable.key == "last_completed"))
