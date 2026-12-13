"""The currencies the figures are quoted in, and converting them to dollars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def _currencies(db: Session) -> set[str]:
    """Return the currencies the stored securities are quoted in."""
    from sqlalchemy import select

    from equicast.screener._db._models import _InstrumentTable as Instrument

    return {value for value in db.scalars(select(Instrument.currency).distinct()) if value}


def _convert_missing(db: Session, rates: dict[str, float]) -> None:
    """Fill in the dollar market cap of rows that have a market cap but no rate yet.

    A market cap that cannot be real (see ``plausible``) is left empty, as it was when the
    row was stored with a rate.
    """
    from sqlalchemy import or_

    from equicast.screener._currencies import _MINOR_DIVISORS
    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._duplicates import MIN_TURNOVER
    from equicast.screener._store._rules._market_cap import _max_market_cap
    from equicast.screener._store._statements import _update_instruments

    for currency, rate in rates.items():
        traded = Instrument.price * Instrument.avg_volume * rate / _MINOR_DIVISORS.get(currency, 1)
        db.execute(
            _update_instruments()
            .where(
                Instrument.currency == currency,
                Instrument.market_cap.is_not(None),
                Instrument.market_cap_usd.is_(None),
                Instrument.market_cap * rate <= _max_market_cap(),
                or_(
                    Instrument.price.is_(None),
                    Instrument.avg_volume.is_(None),
                    traded >= Instrument.market_cap * rate * MIN_TURNOVER,
                ),
            )
            .values(market_cap_usd=Instrument.market_cap * rate)
        )


def _unconverted_currencies(db: Session) -> set[str]:
    """Return the currencies of rows that have a market cap but no dollar market cap."""
    from sqlalchemy import select

    from equicast.screener._db._models import _InstrumentTable as Instrument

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
