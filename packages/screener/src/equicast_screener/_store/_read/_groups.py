"""The exchanges, sectors and industries the securities fall into."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

    from sqlalchemy.orm import Session


def _exchanges(
    db: Session, instrument_type: str, region: str | None = None
) -> list[tuple[str, int]]:
    """Return the exchanges of a type's securities with figures and how many each has.

    Largest first; limited to one region when given.
    """
    from sqlalchemy import func, select

    from equicast_screener._db._models import _InstrumentTable as Instrument

    statement = (
        select(Instrument.exchange, func.count())
        .where(
            Instrument.type == instrument_type,
            Instrument.price.is_not(None),
            Instrument.exchange != "",
        )
        .group_by(Instrument.exchange)
        .order_by(func.count().desc(), Instrument.exchange)
    )
    if region:
        statement = statement.where(Instrument.region == region)
    return [(str(name), int(count)) for name, count in db.execute(statement)]


def _sectors(db: Session, instrument_type: str) -> list[tuple[str, int]]:
    """Return the sectors of a type's securities with figures and how many each has, by name."""
    from equicast_screener._db._models import _InstrumentTable as Instrument

    return _groups(db, Instrument.sector, instrument_type, None)


def _industries(
    db: Session, instrument_type: str, sector: str | None = None
) -> list[tuple[str, int]]:
    """Return the industries of a type's securities, in one sector when given, by name."""
    from equicast_screener._db._models import _InstrumentTable as Instrument

    return _groups(db, Instrument.industry, instrument_type, sector)


def _families(db: Session, instrument_type: str) -> list[tuple[str, int]]:
    """Return the fund families of a type's securities with figures and how many each has."""
    from equicast_screener._db._models import _InstrumentTable as Instrument

    return _groups(db, Instrument.fund_family, instrument_type, None)


def _categories(db: Session, instrument_type: str) -> list[tuple[str, int]]:
    """Return the fund categories of a type's securities with figures and how many each has."""
    from equicast_screener._db._models import _InstrumentTable as Instrument

    return _groups(db, Instrument.fund_category, instrument_type, None)


def _groups(
    db: Session, column: Any, instrument_type: str, sector: str | None
) -> list[tuple[str, int]]:
    from sqlalchemy import func, select

    from equicast_screener._db._models import _InstrumentTable as Instrument

    statement = (
        select(column, func.count())
        .where(Instrument.type == instrument_type, Instrument.price.is_not(None), column != "")
        .group_by(column)
        .order_by(column)
    )
    if sector:
        statement = statement.where(Instrument.sector == sector)
    return [(str(name), int(count)) for name, count in db.execute(statement)]
