"""Adds, finds, edits and orders the items of watchlists."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._db._watchlists._lists import _ListsPart

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast._db._watchlists._rows import _ItemRow
    from equicast._db.models import WatchlistItemTable


class _ItemsPart(_ListsPart):
    """Adds, finds, edits and orders the items of watchlists."""

    def _items(self, watchlist_id: int) -> list[_ItemRow]:
        """Return the watchlist's items in their chosen order."""
        from equicast._db._watchlists._rows import _item_row

        with self._database.session() as session:
            return [_item_row(item) for item in self._stored(session, watchlist_id).values()]

    def _add_items(
        self,
        watchlist_ids: list[int],
        entries: list[tuple[str, float | None, str | None]],
        now: str,
    ) -> dict[int, list[str]]:
        """Add ``(symbol, price, currency)`` entries to each list, all or nothing.

        Returns the symbols each list already had, which are skipped.
        """
        from equicast._db.models import WatchlistItemTable

        skipped: dict[int, list[str]] = {}
        with self._database.session() as session:
            for watchlist_id in watchlist_ids:
                stored = self._stored(session, watchlist_id)
                position = self._next_position(stored)
                skipped[watchlist_id] = [s for s, _, _ in entries if s.casefold() in stored]
                for symbol, price, currency in entries:
                    if symbol.casefold() in stored:
                        continue
                    session.add(
                        WatchlistItemTable(
                            watchlist_id=watchlist_id,
                            symbol=symbol,
                            position=position,
                            added_at=now,
                            added_price=price,
                            added_currency=currency,
                        )
                    )
                    position += 1
                if len(skipped[watchlist_id]) < len(entries):
                    self._touch(session, watchlist_id, now)
            session.commit()
        return skipped

    def _update_note(self, watchlist_id: int, symbol: str, note: str, now: str) -> None:
        """Store the note of one item.

        Raises:
            UnknownWatchlistItemError: If the watchlist does not have the symbol.
        """
        with self._database.session() as session:
            self._require(self._stored(session, watchlist_id), [symbol])[0].note = note
            self._touch(session, watchlist_id, now)
            session.commit()

    def _remove_items(self, watchlist_id: int, symbols: list[str], now: str) -> None:
        """Remove the symbols, all or nothing.

        Raises:
            UnknownWatchlistItemError: If the watchlist does not have one of them.
        """
        with self._database.session() as session:
            for item in self._require(self._stored(session, watchlist_id), symbols):
                session.delete(item)
            self._touch(session, watchlist_id, now)
            session.commit()

    def _reorder_items(self, watchlist_id: int, symbols: list[str], now: str) -> None:
        """Place the items in the order given, which must name each of them once.

        Raises:
            ValidationError: If the symbols are not exactly those in the watchlist.
        """
        from equicast.errors import ValidationError

        with self._database.session() as session:
            stored = self._stored(session, watchlist_id)
            if sorted(s.casefold() for s in symbols) != sorted(stored):
                raise ValidationError("the new order must list every symbol in the watchlist once")
            for position, symbol in enumerate(symbols):
                stored[symbol.casefold()].position = position
            self._touch(session, watchlist_id, now)
            session.commit()

    @staticmethod
    def _stored(session: Session, watchlist_id: int) -> dict[str, WatchlistItemTable]:
        """Return the items of a list keyed by casefolded symbol, in order."""
        from sqlalchemy import select

        from equicast._db.models import WatchlistItemTable

        query = (
            select(WatchlistItemTable)
            .where(WatchlistItemTable.watchlist_id == watchlist_id)
            .order_by(WatchlistItemTable.position, WatchlistItemTable.id)
        )
        return {item.symbol.casefold(): item for item in session.scalars(query)}

    @staticmethod
    def _require(
        stored: dict[str, WatchlistItemTable], symbols: list[str]
    ) -> list[WatchlistItemTable]:
        from equicast.errors import UnknownWatchlistItemError

        for symbol in symbols:
            if symbol.casefold() not in stored:
                raise UnknownWatchlistItemError(f"{symbol} is not in this watchlist")
        return [stored[symbol.casefold()] for symbol in symbols]

    @staticmethod
    def _next_position(stored: dict[str, WatchlistItemTable]) -> int:
        return max((item.position for item in stored.values()), default=-1) + 1

    @staticmethod
    def _touch(session: Session, watchlist_id: int, now: str) -> None:
        from sqlalchemy import update

        from equicast._db.models import WatchlistTable

        session.execute(
            update(WatchlistTable).where(WatchlistTable.id == watchlist_id).values(updated_at=now)
        )

    def _symbols_of_guid(self, guid: str) -> list[str]:
        """Return every symbol on any watchlist of the user with this GUID, sorted."""
        from sqlalchemy import select

        from equicast._db.models import UserTable, WatchlistItemTable, WatchlistTable

        query = (
            select(WatchlistItemTable.symbol)
            .join(WatchlistTable, WatchlistTable.id == WatchlistItemTable.watchlist_id)
            .join(UserTable, UserTable.id == WatchlistTable.user_id)
            .where(UserTable.guid == guid)
        )
        with self._database.session() as session:
            return sorted({symbol.upper() for symbol in session.scalars(query)})

    def _memberships(self, user_id: int) -> dict[str, list[int]]:
        """Return, for each symbol the user watches, the ids of the lists that hold it."""
        from sqlalchemy import select

        from equicast._db.models import WatchlistItemTable, WatchlistTable

        query = (
            select(WatchlistItemTable.symbol, WatchlistTable.id)
            .join(WatchlistTable, WatchlistTable.id == WatchlistItemTable.watchlist_id)
            .where(WatchlistTable.user_id == user_id)
            .order_by(WatchlistTable.position, WatchlistTable.id)
        )
        found: dict[str, list[int]] = {}
        with self._database.session() as session:
            for symbol, watchlist_id in session.execute(query):
                found.setdefault(symbol.upper(), []).append(watchlist_id)
        return found
