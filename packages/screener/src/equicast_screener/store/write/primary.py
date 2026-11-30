"""Marking which listing of a stock is the main one."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def mark_primary(db: Session, rates: dict[str, float]) -> int:
    """Mark each stock listed on several exchanges as main or a copy; return the copies.

    A company's copies are hidden from a screen unless it asks for them (see
    ``equicast_screener.duplicates``).
    """
    from sqlalchemy import bindparam, select

    from equicast_screener.db.models import InstrumentTable as Instrument
    from equicast_screener.duplicates import Listed, secondary_listings
    from equicast_screener.store.statements import update_instruments

    records = db.execute(
        select(
            Instrument.symbol,
            Instrument.name,
            Instrument.exchange,
            Instrument.currency,
            Instrument.price,
            Instrument.avg_volume,
            Instrument.market_cap_usd,
        ).where(Instrument.type == "EQUITY", Instrument.market_cap_usd.is_not(None))
    ).all()
    copies = secondary_listings(
        (
            Listed(
                symbol=record.symbol,
                name=record.name,
                exchange=record.exchange,
                currency=record.currency,
                price=record.price,
                average_volume=record.avg_volume,
                market_cap_usd=record.market_cap_usd,
            )
            for record in records
        ),
        rates,
    )
    db.execute(update_instruments().where(Instrument.is_primary.is_(False)).values(is_primary=True))
    if copies:
        db.execute(
            update_instruments()
            .where(Instrument.symbol == bindparam("sym"))
            .values(is_primary=False),
            [{"sym": symbol} for symbol in copies],
        )
    return len(copies)
