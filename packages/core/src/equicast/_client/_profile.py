"""A signed-in user's profile, password, recovery answers and preferences."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.models import GeneralSettings, MarketSettings, Scope, User
    from equicast.users._store._store import _UserStore


class Profile:
    """Who the user is and how they have set equiCast up."""

    def __init__(
        self,
        database: Database,
        scope: _Scope,
        users: _UserStore,
        on_change: Callable[[User], None],
    ) -> None:
        from equicast.settings._store import _SettingsStore

        self._users = users
        self._settings = _SettingsStore(database)
        self._scope = scope
        self._on_change = on_change

    def update(
        self,
        username: str,
        first_name: str,
        last_name: str,
        picture: bytes | None,
        picture_type: str | None,
    ) -> User:
        """Change the user's name and picture."""
        user = self._users.update_profile(
            self._scope.id, username, first_name, last_name, picture, picture_type
        )
        self._on_change(user)
        return user

    def update_settings(self, general: GeneralSettings, market: MarketSettings) -> User:
        """Change the user's preferences."""
        user = self._settings.update(self._scope.id, general, market)
        self._on_change(user)
        return user

    def change_password(self, current_password: str, new_password: str) -> None:
        """Change the password."""
        self._users.change_password(self._scope.id, current_password, new_password)

    def delete(self, password: str) -> None:
        """Delete the user and everything they own, then log the session out."""
        self._users.delete_account(self._scope.id, password)
        self._scope.end()

    def recovery_choices(self) -> list[int]:
        """Return the indexes of the security questions the user answered."""
        return self._users.recovery_choices(self._scope.id)

    def set_recovery(self, recovery: list[tuple[int, str]]) -> None:
        """Set the security answers used to reset a forgotten password."""
        self._users.set_recovery(self._scope.id, recovery)

    def guid(self) -> str | None:
        """Return the GUID that names this user's cache folders, or ``None`` once deleted."""
        return self._users.guid(self._scope.id)

    def screener_scope(self) -> Scope | None:
        """Return the Screener scope the user saved, or ``None`` if they never chose one."""
        return self._users.scope(self._scope.id)

    def set_screener_scope(self, scope: Scope) -> None:
        """Save the user's Screener scope, replacing any earlier one."""
        self._users.set_scope(self._scope.id, scope)

    def currency(self) -> str:
        """Return the user's default currency."""
        return self._users.currency(self._scope.id)
