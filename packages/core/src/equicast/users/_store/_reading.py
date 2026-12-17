"""What is known about users."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.users._recovery import _RecoveryMixin

if TYPE_CHECKING:
    from pathlib import Path

    from equicast._db._database import Database
    from equicast.screener import Scope


class _ReadingPart(_RecoveryMixin):
    """What is known about users."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db import Database, ScopeRepository, UserRepository

        self._database = Database.of(path)
        self._users = UserRepository(self._database)
        self._scopes = ScopeRepository(self._database)
        self._resets: dict[int, tuple[int, float]] = {}

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._database.path

    def guids(self) -> list[str]:
        """Return every user's cache GUID, oldest account first."""
        return self._users.guids()

    def all_live_refresh_minutes(self) -> list[int]:
        """Return the live price refresh interval every user had chosen."""
        return self._users.live_refresh_minutes()

    def currencies(self) -> set[str]:
        """Return the default currency of every user."""
        return self._users.currencies()

    def guid(self, user_id: int) -> str | None:
        """Return the GUID that names this user's cache folders, or ``None`` if there is no user."""
        return self._users.guid_of(user_id)

    def currency(self, user_id: int) -> str:
        """Return the user's default currency, or ``GBP`` if there is no such user."""
        row = self._users.find_by_id(user_id)
        return row.currency if row else "GBP"

    def live_refresh_minutes(self, user_id: int) -> int:
        """Return how often the user wants live prices refreshed, or 5 if there is no such user."""
        row = self._users.find_by_id(user_id)
        return row.live_refresh_minutes if row else 5

    def scope(self, user_id: int) -> Scope | None:
        """Return the Screener scope the user saved, or ``None`` if they never chose one."""
        from equicast.screener import Scope, ScopeRule

        row = self._scopes.get(user_id)
        if row is None:
            return None
        rules = tuple(ScopeRule(field, values) for field, values in row.rules)
        return Scope(
            everything=row.everything,
            rules=rules,
            limit=row.limit,
            growth_years=row.growth_years,
        )

    def scope_of_guid(self, guid: str) -> Scope | None:
        """Return the saved Screener scope of the user with this cache GUID, if there is one."""
        user_id = self._users.id_of_guid(guid)
        return None if user_id is None else self.scope(user_id)

    def set_scope(self, user_id: int, scope: Scope) -> None:
        """Save the Screener scope of a user, replacing any earlier one.

        Raises:
            UnknownUserError: If no account has this id.
        """
        from equicast._db import ScopeRow
        from equicast.errors import UnknownUserError

        row = ScopeRow(
            scope.everything,
            scope.limit,
            scope.growth_years,
            tuple((rule.field, tuple(rule.values)) for rule in scope.rules),
        )
        if not self._scopes.set(user_id, row):
            raise UnknownUserError("user not found")

    def has_users(self) -> bool:
        """Return whether any account exists."""
        return self._users.any()

    def usernames(self) -> list[str]:
        """Return every username, oldest account first."""
        return self._users.usernames()

    def profiles(self) -> list[tuple[str, bytes | None, str | None]]:
        """Return each ``(username, picture, picture type)``, oldest account first."""
        return self._users.profiles()
