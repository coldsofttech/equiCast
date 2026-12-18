"""A user's watchlists: create, change, order, default and pin."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from equicast._db._database import Database
    from equicast._db._watchlists._rows import _WatchlistRow
    from equicast.models import Watchlist


def _now() -> str:
    from datetime import UTC, datetime

    return datetime.now(UTC).isoformat()


class _ListsStore:
    """A user's watchlists. Once any of them is used, exactly one is the default."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db._database import Database
        from equicast._db._watchlists._repository import _WatchlistRepository

        self._watchlists = _WatchlistRepository(Database.of(path))

    def _all(self, user_id: int) -> list[Watchlist]:
        """Return the user's watchlists in order, creating the default one on first use."""
        from equicast.watchlists._mapping import _watchlist_from_row

        return [_watchlist_from_row(row) for row in self._ensure_default(user_id)]

    def _get(self, user_id: int, watchlist_id: int) -> Watchlist:
        """Return one watchlist.

        Raises:
            UnknownWatchlistError: If the user has no watchlist with this id.
        """
        from equicast.watchlists._mapping import _watchlist_from_row

        return _watchlist_from_row(self._require(user_id, watchlist_id))

    def _create(
        self, user_id: int, name: str, description: str = "", icon: str | None = None
    ) -> Watchlist:
        """Add a watchlist.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            WatchlistExistsError: If the user already has a watchlist with this name.
        """
        from equicast.watchlists._validation import _validate

        name, description, icon = _validate(name, description, icon)
        self._ensure_default(user_id)
        return self._get(user_id, self._watchlists._add(user_id, name, description, icon, _now()))

    def _change(
        self,
        user_id: int,
        watchlist_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Watchlist:
        """Store new details for a watchlist.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            UnknownWatchlistError: If the user has no watchlist with this id.
            WatchlistExistsError: If the user already has another watchlist with this name.
        """
        from equicast.watchlists._validation import _validate

        name, description, icon = _validate(name, description, icon)
        self._require(user_id, watchlist_id)
        self._watchlists._update(watchlist_id, name, description, icon, _now())
        return self._get(user_id, watchlist_id)

    def _remove(self, user_id: int, watchlist_id: int) -> None:
        """Delete a watchlist other than the default, with its items.

        Raises:
            UnknownWatchlistError: If the user has no watchlist with this id.
            WatchlistDefaultError: If it is the default watchlist.
        """
        from equicast.errors import WatchlistDefaultError

        if self._require(user_id, watchlist_id).is_default:
            raise WatchlistDefaultError("the default watchlist cannot be deleted")
        self._watchlists._delete(watchlist_id)

    def _order(self, user_id: int, watchlist_ids: list[int]) -> list[Watchlist]:
        """Place the watchlists in the order given.

        Raises:
            ValidationError: If the ids are not exactly the user's watchlists.
        """
        from equicast.errors import ValidationError

        current = [row.id for row in self._ensure_default(user_id)]
        if sorted(watchlist_ids) != sorted(current):
            raise ValidationError("the new order must list every watchlist once")
        self._watchlists._reorder(watchlist_ids)
        return self._all(user_id)

    def _make_default(self, user_id: int, watchlist_id: int) -> Watchlist:
        """Make a watchlist the default.

        Raises:
            UnknownWatchlistError: If the user has no watchlist with this id.
        """
        self._require(user_id, watchlist_id)
        self._watchlists._set_default(user_id, watchlist_id)
        return self._get(user_id, watchlist_id)

    def _pin(self, user_id: int, watchlist_id: int, pinned: bool = True) -> Watchlist:
        """Pin or unpin a watchlist.

        Raises:
            UnknownWatchlistError: If the user has no watchlist with this id.
            WatchlistPinLimitError: If as many watchlists as allowed are already pinned.
        """
        from equicast.errors import WatchlistPinLimitError
        from equicast.watchlists._validation import _limit

        row = self._require(user_id, watchlist_id)
        limit = _limit("pinned")
        already = sum(other.pinned for other in self._watchlists._for_user(user_id))
        if pinned and not row.pinned and already >= limit:
            raise WatchlistPinLimitError(f"at most {limit} watchlists can be pinned")
        self._watchlists._set_pinned(watchlist_id, pinned)
        return self._get(user_id, watchlist_id)

    def _require(self, user_id: int, watchlist_id: int) -> _WatchlistRow:
        from equicast.errors import UnknownWatchlistError

        for row in self._ensure_default(user_id):
            if row.id == watchlist_id:
                return row
        raise UnknownWatchlistError("watchlist not found")

    def _ensure_default(self, user_id: int) -> list[_WatchlistRow]:
        """Return the user's watchlists, first making sure one of them is the default."""
        from equicast.errors import WatchlistExistsError
        from equicast.watchlists._validation import _default_name

        rows = self._watchlists._for_user(user_id)
        if any(row.is_default for row in rows):
            return rows
        if rows:
            self._watchlists._set_default(user_id, rows[0].id)
        else:
            try:
                new_id = self._watchlists._add(user_id, _default_name(), "", None, _now())
                self._watchlists._set_pinned(new_id, True)
            except WatchlistExistsError:
                # Another request created it at the same moment.
                new_id = self._watchlists._for_user(user_id)[0].id
            self._watchlists._set_default(user_id, new_id)
        return self._watchlists._for_user(user_id)
