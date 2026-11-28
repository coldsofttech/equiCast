"""Reads and writes of the ``accounts`` table."""

import sqlite3
from typing import NamedTuple

from equicast.db.database import Database
from equicast.errors import AccountExistsError


class AccountRow(NamedTuple):
    """An ``accounts`` row."""

    id: int
    user_id: int
    name: str
    account_type: str
    description: str
    vendor: str
    icon: str | None


_COLUMNS = "id, user_id, name, account_type, description, vendor, icon"


class AccountRepository:
    """Store and look up investment account rows."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def add(
        self,
        user_id: int,
        name: str,
        account_type: str,
        description: str,
        vendor: str,
        icon: str | None,
    ) -> AccountRow:
        """Insert an account and return the stored row.

        Raises:
            AccountExistsError: If the user already has an account with this name.
        """
        with self._database.connect() as db:
            try:
                cursor = db.execute(
                    "INSERT INTO accounts "
                    "(user_id, name, account_type, description, vendor, icon) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (user_id, name, account_type, description, vendor, icon),
                )
            except sqlite3.IntegrityError:
                raise AccountExistsError("you already have an account with this name") from None
            db.commit()
            account_id = int(cursor.lastrowid or 0)
        return AccountRow(account_id, user_id, name, account_type, description, vendor, icon)

    def for_user(self, user_id: int) -> list[AccountRow]:
        """Return the user's accounts, oldest first."""
        with self._database.connect() as db:
            rows = db.execute(
                f"SELECT {_COLUMNS} FROM accounts WHERE user_id = ? ORDER BY id",
                (user_id,),
            ).fetchall()
        return [AccountRow(*row) for row in rows]
