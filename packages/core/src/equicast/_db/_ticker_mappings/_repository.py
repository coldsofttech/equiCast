"""Reads and writes of the ``ticker_mappings`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast._db._database import Database
    from equicast._db._ticker_mappings._rows import TickerMappingRow


class TickerMappingRepository:
    """Store and look up the symbols a user mapped a broker's tickers to."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def saved(self, user_id: int, source: str) -> dict[tuple[str, str], str]:
        """Return the user's symbols for a source, keyed by upper-case ``(ticker, isin)``."""
        from sqlalchemy import select

        from equicast._db.models import TickerMappingTable

        with self._database.session() as session:
            return {
                (row.source_ticker.upper(), row.isin.upper()): row.symbol
                for row in session.scalars(
                    select(TickerMappingTable).where(
                        TickerMappingTable.user_id == user_id, TickerMappingTable.source == source
                    )
                )
            }

    def upsert(
        self,
        user_id: int,
        source: str,
        mappings: Iterable[tuple[str, str, str, str, str]],
    ) -> None:
        """Save ``(source_ticker, isin, symbol, exchange, currency)`` mappings, all or nothing."""
        from equicast._db._ticker_mappings._mappings import _add_mappings

        with self._database.session() as session:
            _add_mappings(session, user_id, source, mappings)
            session.commit()

    def for_user(self, user_id: int, query: str = "") -> list[TickerMappingRow]:
        """Return the user's mappings, ordered by broker ticker; ``query`` matches a part of it."""
        from sqlalchemy import or_, select

        from equicast._db._ticker_mappings._rows import _row
        from equicast._db.models import TickerMappingTable

        statement = select(TickerMappingTable).where(TickerMappingTable.user_id == user_id)
        query = query.strip()
        if query:
            like = f"%{query}%"
            statement = statement.where(
                or_(
                    TickerMappingTable.source_ticker.ilike(like),
                    TickerMappingTable.symbol.ilike(like),
                    TickerMappingTable.isin.ilike(like),
                )
            )
        with self._database.session() as session:
            return [
                _row(row)
                for row in session.scalars(
                    statement.order_by(TickerMappingTable.source_ticker, TickerMappingTable.id)
                )
            ]

    def set_symbol(self, user_id: int, mapping_id: int, symbol: str) -> TickerMappingRow | None:
        """Change a mapping's symbol; return it, or ``None`` if the user has no such mapping."""
        from datetime import UTC, datetime

        from sqlalchemy import select

        from equicast._db._ticker_mappings._rows import _row
        from equicast._db.models import TickerMappingTable

        with self._database.session() as session:
            row = session.scalar(
                select(TickerMappingTable).where(
                    TickerMappingTable.user_id == user_id, TickerMappingTable.id == mapping_id
                )
            )
            if row is None:
                return None
            row.symbol = symbol
            row.exchange = ""
            row.updated_at = datetime.now(UTC).isoformat()
            session.commit()
            return _row(row)

    def delete(self, user_id: int, mapping_id: int) -> bool:
        """Remove a mapping; return whether there was one."""
        from sqlalchemy import select

        from equicast._db.models import TickerMappingTable

        with self._database.session() as session:
            row = session.scalar(
                select(TickerMappingTable).where(
                    TickerMappingTable.user_id == user_id, TickerMappingTable.id == mapping_id
                )
            )
            if row is None:
                return False
            session.delete(row)
            session.commit()
            return True
