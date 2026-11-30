"""The currencies the figures are quoted in, and converting them to dollars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def currencies(db: Session) -> set[str]:
    """Return the currencies the stored securities are quoted in."""
    from sqlalchemy import select

    from equicast_screener.db.models import InstrumentTable as Instrument

    return {value for value in db.scalars(select(Instrument.currency).distinct()) if value}


def convert_missing(db: Session, rates: dict[str, float]) -> None:
    """Fill in the dollar market cap of rows that have a market cap but no rate yet.

    A market cap that cannot be real (see ``plausible``) is left empty, as it was when the
    row was stored with a rate.
    """
    from sqlalchemy import or_

    from equicast_screener.currencies import MINOR_DIVISORS
    from equicast_screener.db.models import InstrumentTable as Instrument
    from equicast_screener.duplicates import MIN_TURNOVER
    from equicast_screener.store.rules.market_cap import max_market_cap
    from equicast_screener.store.statements import update_instruments

    for currency, rate in rates.items():
        traded = Instrument.price * Instrument.avg_volume * rate / MINOR_DIVISORS.get(currency, 1)
        db.execute(
            update_instruments()
            .where(
                Instrument.currency == currency,
                Instrument.market_cap.is_not(None),
                Instrument.market_cap_usd.is_(None),
                Instrument.market_cap * rate <= max_market_cap(),
                or_(
                    Instrument.price.is_(None),
                    Instrument.avg_volume.is_(None),
                    traded >= Instrument.market_cap * rate * MIN_TURNOVER,
                ),
            )
            .values(market_cap_usd=Instrument.market_cap * rate)
        )


def unconverted_currencies(db: Session) -> set[str]:
    """Return the currencies of rows that have a market cap but no dollar market cap."""
    from sqlalchemy import select

    from equicast_screener.db.models import InstrumentTable as Instrument

    return set(
        db.scalars(
            select(Instrument.currency)
            .distinct()
            .where(
                Instrument.market_cap.is_not(None),
                Instrument.market_cap_usd.is_(None),
                Instrument.currency != "",
            )
        )
    )
