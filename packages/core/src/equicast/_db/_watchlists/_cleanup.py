"""Removes a user's watchlists as part of removing the user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def _delete_for_user(session: Session, user_id: int) -> None:
    """Remove every watchlist of the user, with its items. The caller commits."""
    from sqlalchemy import delete, select

    from equicast._db.models import WatchlistItemTable, WatchlistTable

    owned = select(WatchlistTable.id).where(WatchlistTable.user_id == user_id)
    session.execute(delete(WatchlistItemTable).where(WatchlistItemTable.watchlist_id.in_(owned)))
    session.execute(delete(WatchlistTable).where(WatchlistTable.user_id == user_id))
