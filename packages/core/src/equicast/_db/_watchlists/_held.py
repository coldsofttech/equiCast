"""The securities a user holds, each once however many accounts and pies have it."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._database import Database
    from equicast.watchlists._held import HeldInstrument


def _held(
    database: Database,
    *,
    user_id: int | None = None,
    guid: str | None = None,
    account_id: int | None = None,
) -> list[HeldInstrument]:
    """Return what a user, named by id or GUID, holds a quantity of, sorted by symbol.

    With ``account_id``, only what is held in that one account of theirs.
    """
    from sqlalchemy import select

    from equicast._db.models import AccountTable, HoldingTable, UserTable
    from equicast.watchlists._held import HeldInstrument

    query = (
        select(
            HoldingTable.ticker,
            HoldingTable.name,
            HoldingTable.instrument_type,
            HoldingTable.website,
        )
        .join(AccountTable, AccountTable.id == HoldingTable.account_id)
        .join(UserTable, UserTable.id == AccountTable.user_id)
        .where(
            UserTable.id == user_id if guid is None else UserTable.guid == guid,
            HoldingTable.quantity > 0,
        )
        .order_by(HoldingTable.id)
    )
    if account_id is not None:
        query = query.where(AccountTable.id == account_id)
    found: dict[str, HeldInstrument] = {}
    with database.session() as session:
        for ticker, name, instrument_type, website in session.execute(query):
            symbol = ticker.upper()
            seen = found.get(symbol, HeldInstrument(symbol))
            # A later holding fills what an earlier one did not know.
            found[symbol] = HeldInstrument(
                symbol,
                seen.name or name,
                seen.instrument_type or instrument_type,
                seen.website or website,
            )
    return [found[symbol] for symbol in sorted(found)]
