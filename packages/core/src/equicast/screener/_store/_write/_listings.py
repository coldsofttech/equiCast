"""Make the stored securities match the listings."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable
    from typing import Any

    from sqlalchemy import Select
    from sqlalchemy.orm import Session

    from equicast.screener._models import Listing


def _sync_listings(db: Session, listings: Iterable[Listing]) -> int:
    """Make the stored securities match the listings; return how many there are.

    A new listing is added with no figures, a known one keeps its figures and has its type and
    region updated, and one that is no longer listed is removed. The name, exchange and
    currency of a listing are the vendor's once it has given them (see ``apply``); until then
    the listing's own are kept.
    """
    from sqlalchemy import column, func, select, table, text
    from sqlalchemy.dialects.sqlite import insert

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._statements import _delete_instruments, _listing_wins

    rows = [
        {
            "symbol": item.symbol,
            "name": item.name,
            "type": item.instrument_type,
            "exchange": item.exchange,
            "region": item.region,
            "currency": item.currency,
        }
        for item in listings
    ]
    statement = insert(Instrument)
    given = statement.excluded
    statement = statement.on_conflict_do_update(
        index_elements=[Instrument.symbol],
        set_={
            "type": given.type,
            "region": given.region,
            "name": _listing_wins(given.name, Instrument.name),
            "exchange": _listing_wins(given.exchange, Instrument.exchange),
            "currency": _listing_wins(given.currency, Instrument.currency),
        },
    )
    db.execute(text("DROP TABLE IF EXISTS listed"))
    db.execute(text("CREATE TEMP TABLE listed (symbol TEXT PRIMARY KEY)"))
    if rows:
        db.execute(statement, rows)
        db.execute(
            text("INSERT OR IGNORE INTO listed VALUES (:symbol)"),
            [{"symbol": row["symbol"]} for row in rows],
        )
    listed: Select[Any] = select(column("symbol")).select_from(table("listed"))
    db.execute(_delete_instruments().where(Instrument.symbol.not_in(listed)))
    db.execute(text("DROP TABLE listed"))
    return int(db.scalar(select(func.count()).select_from(Instrument)) or 0)
