"""Investment accounts (ISA, GIA and so on) kept in the local SQLite database."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from equicast._db._database import Database
    from equicast.models import Account


class _AccountStore:
    """Create, change and list a user's investment accounts."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db import (
            AccountRepository,
            Database,
            HoldingRepository,
            PieRepository,
            UserRepository,
        )

        database = Database.of(path)
        self._users = UserRepository(database)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._pies = PieRepository(database)

    def create(
        self,
        user_id: int,
        name: str,
        account_type: str,
        description: str = "",
        vendor: str = "",
        icon: str | None = None,
    ) -> Account:
        """Add an account for a user.

        Raises:
            ValidationError: If the name is empty, a value is too long or the type is unsupported.
            AccountExistsError: If the user already has an account with this name.
            UnknownUserError: If no user has this id.
        """
        from equicast.accounts._mapping import _account_from_row
        from equicast.accounts._validation import _validate
        from equicast.errors import UnknownUserError

        name, description, vendor, icon = _validate(name, account_type, description, vendor, icon)
        if self._users.find_by_id(user_id) is None:
            raise UnknownUserError("user not found")
        return _account_from_row(
            self._accounts.add(user_id, name, account_type, description, vendor, icon)
        )

    def for_user(self, user_id: int) -> list[Account]:
        """Return the user's accounts, oldest first."""
        from equicast.accounts._mapping import _account_from_row

        return [_account_from_row(row) for row in self._accounts.for_user(user_id)]

    def get(self, user_id: int, account_id: int) -> Account:
        """Return one of the user's accounts.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.accounts._mapping import _account_from_row
        from equicast.errors import UnknownAccountError

        row = self._accounts.find(user_id, account_id)
        if row is None:
            raise UnknownAccountError("account not found")
        return _account_from_row(row)

    def update(
        self,
        user_id: int,
        account_id: int,
        name: str,
        account_type: str,
        description: str = "",
        vendor: str = "",
        icon: str | None = None,
    ) -> Account:
        """Change an account's details.

        Raises:
            ValidationError: If the name is empty, a value is too long or the type is unsupported.
            AccountExistsError: If the user already has another account with this name.
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.accounts._mapping import _account_from_row
        from equicast.accounts._validation import _validate
        from equicast.errors import UnknownAccountError

        name, description, vendor, icon = _validate(name, account_type, description, vendor, icon)
        row = self._accounts.update(
            user_id, account_id, name, account_type, description, vendor, icon
        )
        if row is None:
            raise UnknownAccountError("account not found")
        return _account_from_row(row)

    def delete(self, user_id: int, account_id: int) -> None:
        """Remove an account.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.errors import UnknownAccountError

        if not self._accounts.delete(user_id, account_id):
            raise UnknownAccountError("account not found")
        self._holdings.delete_for_account(account_id)
        self._pies.delete_for_account(account_id)
