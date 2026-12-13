"""Store the figures fetched for the securities."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy import ColumnElement
    from sqlalchemy.orm import Session

    from equicast.market import Snapshot


def _apply(
    db: Session,
    requested: list[str],
    found: list[Snapshot],
    rates: dict[str, float],
    now: float,
    fundamentals_before: float | None = None,
    identity_before: float | None = None,
) -> None:
    """Store the figures for the symbols found and note the others as unknown.

    The price and the day change are always stored. The market cap, P/E, dividend yield and
    average volume are stored only for rows whose were fetched before ``fundamentals_before``
    (or never); leave it out to store them for every row. The name, exchange, currency,
    sector and industry follow the same rule with ``identity_before`` (and a stock with no
    sector yet gets the vendor's at once), and are left as they were when the vendor has none.

    ``rates`` gives the US dollars one unit of a currency is worth, by currency code.
    """
    from sqlalchemy import and_, bindparam, or_

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._rules._market_cap import _plausible
    from equicast.screener._store._statements import _update_instruments

    known = {snapshot.symbol.upper() for snapshot in found}
    for snapshot in found:
        symbol = snapshot.symbol.upper()
        db.execute(
            _update_instruments()
            .where(Instrument.symbol == symbol)
            .values(
                price=snapshot.price,
                change_percent=snapshot.change_percent,
                updated_at=now,
                failed_at=None,
            )
        )
        identity = {
            "name": snapshot.name,
            "exchange": snapshot.exchange,
            "currency": snapshot.currency,
            "sector": snapshot.sector,
            "industry": snapshot.industry,
        }
        identity_due: ColumnElement[bool] = Instrument.symbol == symbol
        if identity_before is not None:
            stale = [
                Instrument.identity_at.is_(None),
                Instrument.identity_at < identity_before,
            ]
            if snapshot.sector:
                stale.append(Instrument.sector == "")
            identity_due = and_(identity_due, or_(*stale))
        db.execute(
            _update_instruments()
            .where(identity_due)
            .values(
                identity_at=now,
                **{key: value for key, value in identity.items() if value},
            )
        )
        rate = rates.get(snapshot.currency)
        cap = snapshot.market_cap
        converted = cap * rate if cap is not None and rate is not None else None
        fundamentals_due: ColumnElement[bool] = Instrument.symbol == symbol
        if fundamentals_before is not None:
            fundamentals_due = and_(
                fundamentals_due,
                or_(
                    Instrument.fundamentals_at.is_(None),
                    Instrument.fundamentals_at < fundamentals_before,
                ),
            )
        db.execute(
            _update_instruments()
            .where(fundamentals_due)
            .values(
                market_cap=cap,
                market_cap_usd=_plausible(
                    converted,
                    snapshot.price,
                    snapshot.average_volume,
                    snapshot.currency,
                    rate,
                ),
                pe_ratio=snapshot.pe_ratio,
                dividend_yield=snapshot.dividend_yield,
                avg_volume=snapshot.average_volume,
                volume_24h=snapshot.volume_24h,
                circulating_supply=snapshot.circulating_supply,
                expiry=snapshot.expiry,
                open_interest=snapshot.open_interest,
                fundamentals_at=now,
            )
        )
    unknown = [{"sym": symbol} for symbol in requested if symbol.upper() not in known]
    if unknown:
        db.execute(
            _update_instruments()
            .where(Instrument.symbol == bindparam("sym"))
            .values(failed_at=now),
            unknown,
        )
