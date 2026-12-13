"""Marking which listing of a stock is the main one."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def _mark_primary(db: Session, rates: dict[str, float]) -> int:
    """Mark each stock listed on several exchanges as main or a copy; return the copies.

    A company's copies are hidden from a screen unless it asks for them (see
    ``equicast.screener._duplicates``).
    """
    from sqlalchemy import bindparam, select

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._duplicates import _Listed, _secondary_listings
    from equicast.screener._store._statements import _update_instruments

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
    copies = _secondary_listings(
        (
            _Listed(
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
    db.execute(
        _update_instruments().where(Instrument.is_primary.is_(False)).values(is_primary=True)
    )
    if copies:
        db.execute(
            _update_instruments()
            .where(Instrument.symbol == bindparam("sym"))
            .values(is_primary=False),
            [{"sym": symbol} for symbol in copies],
        )
    return len(copies)
