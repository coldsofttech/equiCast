"""The one entry point: open a database, register users and log them in."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from equicast._client._session import Session
    from equicast.models import Scope, User, UserProfile
    from equicast.settings._app import _AppSettingsStore


class EquiCast:
    """Open an equiCast database once; log in to get a ``Session`` for a user.

    ``path`` is the SQLite file; ``None`` uses the default location. The file is created and
    brought up to date here, once, however many sessions follow.
    """

    def __init__(self, path: Path | None = None) -> None:
        from equicast._db._database import Database
        from equicast.users._store._store import _UserStore

        self._database = Database.of(path)
        self._users = _UserStore(self._database)

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._database.path

    def register(
        self, username: str, password: str, recovery: list[tuple[int, str]] | None = None
    ) -> User:
        """Create a user, with security answers when given. Does not log them in."""
        return self._users.register(username, password, recovery)

    def login(self, username: str, password: str) -> Session:
        """Check the credentials and return a session for that user.

        Raises:
            InvalidCredentialsError: If the username is unknown or the password is wrong.
        """
        from equicast._client._session import Session

        return Session(self._database, self._users, self._users.authenticate(username, password))

    def profiles(self) -> list[UserProfile]:
        """Return each account's username and picture, oldest first, for a sign-in screen."""
        from equicast.models._user_profile import UserProfile

        return [UserProfile(*row) for row in self._users.profiles()]

    def guids(self) -> list[str]:
        """Return every user's GUID, which names that user's cache folders, oldest first."""
        return self._users.guids()

    def shortest_live_refresh_minutes(self) -> int | None:
        """Return the shortest live price refresh interval any user chose, or ``None`` if no users."""
        return min(self._users.all_live_refresh_minutes(), default=None)

    def base_currencies(self) -> set[str]:
        """Return the default currency of every user, which decides the FX pairs to fetch."""
        return self._users.currencies()

    def screener_scope(self, guid: str) -> Scope | None:
        """Return the saved Screener scope of the user with this GUID, if there is one."""
        return self._users.scope_of_guid(guid)

    def watched_symbols(self, guid: str) -> list[str]:
        """Return every symbol on any watchlist of the user with this GUID."""
        from equicast._db._watchlists._repository import _WatchlistRepository

        return _WatchlistRepository(self._database)._symbols_of_guid(guid)

    def held_symbols(self, guid: str) -> list[str]:
        """Return every ticker the user with this GUID holds, sorted."""
        from equicast._db._watchlists._held import _held

        return [item.symbol for item in _held(self._database, guid=guid)]

    def recovery_questions(self) -> tuple[tuple[str, ...], ...]:
        """Return the security questions a user may choose from."""
        return self._users.recovery_questions()

    def recovery_questions_for(self, username: str) -> list[str]:
        """Return the questions this user answered."""
        return self._users.recovery_questions_for(username)

    def verify_recovery(self, username: str, answers: list[str]) -> None:
        """Check the answers to a user's security questions."""
        self._users.verify_recovery(username, answers)

    def reset_password(self, username: str, answers: list[str], new_password: str) -> None:
        """Set a new password after the security answers were verified."""
        self._users.reset_password(username, answers, new_password)

    def log_level(self) -> str:
        """Return the saved log level."""
        return self._app_settings().log_level

    def set_log_level(self, level: str) -> None:
        """Save the log level."""
        self._app_settings().set_log_level(level)

    def delete_logs(self) -> None:
        """Delete the log files."""
        self._app_settings().delete_logs()

    def _app_settings(self) -> _AppSettingsStore:
        from equicast.settings._app import _AppSettingsStore

        return _AppSettingsStore(self._database)
