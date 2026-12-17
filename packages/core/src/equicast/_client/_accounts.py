"""A signed-in user's accounts."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.models import Account


class Accounts:
    """Create, change and list the user's investment accounts."""

    def __init__(self, database: Database, scope: _Scope) -> None:
        from equicast.accounts._store import _AccountStore

        self._store = _AccountStore(database)
        self._scope = scope

    def create(
        self,
        name: str,
        account_type: str,
        description: str = "",
        vendor: str = "",
        icon: str | None = None,
    ) -> Account:
        """Create an account; see ``_AccountStore.create`` for the errors."""
        return self._store.create(self._scope.id, name, account_type, description, vendor, icon)

    def list(self) -> list[Account]:
        """Return every account of the user."""
        return self._store.for_user(self._scope.id)

    def get(self, account_id: int) -> Account:
        """Return one account."""
        return self._store.get(self._scope.id, account_id)

    def update(
        self,
        account_id: int,
        name: str,
        account_type: str,
        description: str = "",
        vendor: str = "",
        icon: str | None = None,
    ) -> Account:
        """Change an account."""
        return self._store.update(
            self._scope.id, account_id, name, account_type, description, vendor, icon
        )

    def delete(self, account_id: int) -> None:
        """Delete an account and everything in it."""
        self._store.delete(self._scope.id, account_id)
