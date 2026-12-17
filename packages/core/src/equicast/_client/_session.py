"""What a user can do once logged in."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._database import Database
    from equicast.models import User
    from equicast.users._store._store import _UserStore


class Session:
    """A logged-in user: their accounts, holdings, transactions, pies,
    watchlists, goals, imports and profile.

    Get one from ``EquiCast.login``. Every call acts for this user, so no method takes a user id.
    After ``logout`` (or after the user deletes themselves) each call raises
    ``NotLoggedInError``.
    """

    def __init__(self, database: Database, users: _UserStore, user: User) -> None:
        from equicast._client._accounts import Accounts
        from equicast._client._holdings import Holdings
        from equicast._client._goals import Goals
        from equicast._client._imports import Imports
        from equicast._client._pies import Pies
        from equicast._client._profile import Profile
        from equicast._client._scope import _Scope
        from equicast._client._transactions import Transactions
        from equicast._client._watchlists import Watchlists

        self._user = user
        self._scope = _Scope(user.id)
        self.accounts = Accounts(database, self._scope)
        self.holdings = Holdings(database, self._scope)
        self.transactions = Transactions(database, self._scope)
        self.pies = Pies(database, self._scope)
        self.watchlists = Watchlists(database, self._scope)
        self.goals = Goals(database, self._scope)
        self.imports = Imports(database, self._scope)
        self.profile = Profile(database, self._scope, users, self._set_user)

    @property
    def user(self) -> User:
        """The logged-in user, as last read."""
        return self._user

    def logout(self) -> None:
        """End the session."""
        self._scope.end()

    def _set_user(self, user: User) -> None:
        self._user = user
