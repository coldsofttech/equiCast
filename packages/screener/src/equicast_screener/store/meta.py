"""The Screener's settings and what is forgotten when it is cleared."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def get_meta(db: Session, key: str) -> str | None:
    """Return a stored setting or timestamp, or ``None`` if it was never set."""
    from sqlalchemy import select

    from equicast_screener.db.models import MetaTable

    return db.scalar(select(MetaTable.value).where(MetaTable.key == key))


def set_meta(db: Session, key: str, value: str) -> None:
    """Store a setting or timestamp."""
    from sqlalchemy.dialects.sqlite import insert

    from equicast_screener.db.models import MetaTable

    statement = insert(MetaTable).values(key=key, value=value)
    db.execute(
        statement.on_conflict_do_update(
            index_elements=[MetaTable.key], set_={"value": statement.excluded.value}
        )
    )


def clear(db: Session) -> None:
    """Forget every security and when the last refresh finished, keeping the settings."""
    from sqlalchemy import delete

    from equicast_screener.db.models import MetaTable
    from equicast_screener.store.statements import delete_instruments

    db.execute(delete_instruments())
    db.execute(delete(MetaTable).where(MetaTable.key == "last_completed"))
