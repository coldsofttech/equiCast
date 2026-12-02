"""Pies kept in an investment account."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from equicast.pies.mapping import pie_from_row
from equicast.pies.validation import validate

if TYPE_CHECKING:
    from equicast.models import Pie


class PieStore:
    """Add and list the pies of a user's accounts."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AccountRepository, Database, PieRepository

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._pies = PieRepository(database)

    def add(
        self,
        user_id: int,
        account_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Pie:
        """Add a pie to one of the user's accounts.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            UnknownAccountError: If the user has no account with this id.
            PieExistsError: If the account already has a pie with this name.
        """
        name, description, icon = validate(name, description, icon)
        self._require_account(user_id, account_id)
        return pie_from_row(self._pies.add(account_id, name, description, icon))

    def for_account(self, user_id: int, account_id: int) -> list[Pie]:
        """Return the account's pies, oldest first.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        self._require_account(user_id, account_id)
        return [pie_from_row(row) for row in self._pies.for_account(account_id)]

    def _require_account(self, user_id: int, account_id: int) -> None:
        from equicast.errors import UnknownAccountError

        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
