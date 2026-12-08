"""Which securities are due to be fetched."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def _due(
    db: Session, fresh_before: float, retry_before: float, limit: int | None = None
) -> list[str]:
    """Return the symbols to fetch: never fetched first, then the oldest.

    A symbol fetched since ``fresh_before``, or one the vendor did not know since
    ``retry_before``, is left out.
    """
    from sqlalchemy import or_, select

    from equicast_screener._db._models import _InstrumentTable as Instrument

    statement = (
        select(Instrument.symbol)
        .where(
            or_(Instrument.updated_at.is_(None), Instrument.updated_at < fresh_before),
            or_(Instrument.failed_at.is_(None), Instrument.failed_at < retry_before),
        )
        .order_by(Instrument.updated_at.is_not(None), Instrument.updated_at, Instrument.symbol)
    )
    if limit is not None:
        statement = statement.limit(limit)
    return list(db.scalars(statement))
