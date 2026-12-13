"""Adds, finds, orders and removes watchlists."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._database import Database
    from equicast._db._watchlists._rows import _WatchlistRow


class _ListsPart:
    """Adds, finds, orders and removes watchlists."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def _for_user(self, user_id: int) -> list[_WatchlistRow]:
        """Return the user's watchlists in their chosen order."""
        from sqlalchemy import func, select

        from equicast._db._watchlists._rows import _row
        from equicast._db.models import WatchlistItemTable, WatchlistTable

        query = (
            select(WatchlistTable, func.count(WatchlistItemTable.id))
            .outerjoin(WatchlistItemTable, WatchlistItemTable.watchlist_id == WatchlistTable.id)
            .where(WatchlistTable.user_id == user_id)
            .group_by(WatchlistTable.id)
            .order_by(WatchlistTable.position, WatchlistTable.id)
        )
        with self._database.session() as session:
            return [_row(watchlist, count) for watchlist, count in session.execute(query)]

    def _add(self, user_id: int, name: str, description: str, icon: str | None, now: str) -> int:
        """Insert a watchlist after the user's others and return its id.

        Raises:
            WatchlistExistsError: If the user already has a watchlist with this name.
        """
        from sqlalchemy import func, select
        from sqlalchemy.exc import IntegrityError

        from equicast._db.models import WatchlistTable
        from equicast.errors import WatchlistExistsError

        with self._database.session() as session:
            last = session.scalar(
                select(func.max(WatchlistTable.position)).where(WatchlistTable.user_id == user_id)
            )
            watchlist = WatchlistTable(
                user_id=user_id,
                name=name,
                description=description,
                icon=icon,
                position=0 if last is None else last + 1,
                created_at=now,
                updated_at=now,
            )
            session.add(watchlist)
            try:
                session.commit()
            except IntegrityError:
                raise WatchlistExistsError("you already have a watchlist with this name") from None
            return watchlist.id

    def _update(
        self, watchlist_id: int, name: str, description: str, icon: str | None, now: str
    ) -> None:
        """Store new details for a watchlist.

        Raises:
            WatchlistExistsError: If the user already has another watchlist with this name.
        """
        from sqlalchemy import update
        from sqlalchemy.exc import IntegrityError

        from equicast._db.models import WatchlistTable
        from equicast.errors import WatchlistExistsError

        statement = update(WatchlistTable).where(WatchlistTable.id == watchlist_id)
        with self._database.session() as session:
            try:
                session.execute(
                    statement.values(name=name, description=description, icon=icon, updated_at=now)
                )
                session.commit()
            except IntegrityError:
                raise WatchlistExistsError("you already have a watchlist with this name") from None

    def _delete(self, watchlist_id: int) -> None:
        """Remove a watchlist and its items."""
        from sqlalchemy import delete

        from equicast._db.models import WatchlistItemTable, WatchlistTable

        with self._database.session() as session:
            session.execute(
                delete(WatchlistItemTable).where(WatchlistItemTable.watchlist_id == watchlist_id)
            )
            session.execute(delete(WatchlistTable).where(WatchlistTable.id == watchlist_id))
            session.commit()

    def _reorder(self, watchlist_ids: list[int]) -> None:
        """Place the watchlists in the order given."""
        from sqlalchemy import update

        from equicast._db.models import WatchlistTable

        with self._database.session() as session:
            for position, watchlist_id in enumerate(watchlist_ids):
                session.execute(
                    update(WatchlistTable)
                    .where(WatchlistTable.id == watchlist_id)
                    .values(position=position)
                )
            session.commit()

    def _set_default(self, user_id: int, watchlist_id: int) -> None:
        """Make this the user's one default watchlist."""
        from sqlalchemy import update

        from equicast._db.models import WatchlistTable

        mine = update(WatchlistTable).where(WatchlistTable.user_id == user_id)
        with self._database.session() as session:
            # Clear first: the database allows only one default per user at any moment.
            session.execute(mine.values(is_default=False))
            session.execute(mine.where(WatchlistTable.id == watchlist_id).values(is_default=True))
            session.commit()

    def _set_pinned(self, watchlist_id: int, pinned: bool) -> None:
        """Pin or unpin a watchlist."""
        from sqlalchemy import update

        from equicast._db.models import WatchlistTable

        with self._database.session() as session:
            session.execute(
                update(WatchlistTable)
                .where(WatchlistTable.id == watchlist_id)
                .values(pinned=pinned)
            )
            session.commit()
