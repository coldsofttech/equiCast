"""Reads and writes of the ``users`` table."""

import sqlite3
from typing import NamedTuple

from equicast.db.database import Database
from equicast.errors import UserExistsError


class UserRow(NamedTuple):
    """A ``users`` row."""

    id: int
    username: str
    salt: bytes
    password_hash: bytes
    first_name: str = ""
    last_name: str = ""
    picture: bytes | None = None
    picture_type: str | None = None
    currency: str = "GBP"
    transaction_type: str = "average_cost"
    tax_residency: str = "UK"
    income_tax_band: str = "basic"


_COLUMNS = (
    "id, username, salt, password_hash, first_name, last_name, picture, picture_type, "
    "currency, transaction_type, tax_residency, income_tax_band"
)


class UserRepository:
    """Store and look up user rows."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def any(self) -> bool:
        """Return whether any user exists."""
        with self._database.connect() as db:
            return db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None

    def add(self, username: str, salt: bytes, password_hash: bytes) -> int:
        """Insert a user and return its id.

        Raises:
            UserExistsError: If the username is already taken.
        """
        with self._database.connect() as db:
            try:
                cursor = db.execute(
                    "INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?)",
                    (username, salt, password_hash),
                )
            except sqlite3.IntegrityError:
                raise UserExistsError("username is already taken") from None
            db.commit()
            return int(cursor.lastrowid or 0)

    def find(self, username: str) -> UserRow | None:
        """Return the user with this username, or ``None``."""
        with self._database.connect() as db:
            row = db.execute(
                f"SELECT {_COLUMNS} FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        return UserRow(*row) if row else None

    def find_by_id(self, user_id: int) -> UserRow | None:
        """Return the user with this id, or ``None``."""
        with self._database.connect() as db:
            row = db.execute(f"SELECT {_COLUMNS} FROM users WHERE id = ?", (user_id,)).fetchone()
        return UserRow(*row) if row else None

    def update_settings(
        self,
        user_id: int,
        currency: str,
        transaction_type: str,
        tax_residency: str,
        income_tax_band: str,
    ) -> UserRow | None:
        """Overwrite the settings and return the updated row, or ``None`` if unknown."""
        with self._database.connect() as db:
            cursor = db.execute(
                "UPDATE users SET currency = ?, transaction_type = ?, tax_residency = ?, "
                "income_tax_band = ? WHERE id = ?",
                (currency, transaction_type, tax_residency, income_tax_band, user_id),
            )
            db.commit()
        return self.find_by_id(user_id) if cursor.rowcount else None

    def delete(self, user_id: int) -> bool:
        """Remove the user and return whether one existed."""
        with self._database.connect() as db:
            db.execute("DELETE FROM accounts WHERE user_id = ?", (user_id,))
            cursor = db.execute("DELETE FROM users WHERE id = ?", (user_id,))
            db.commit()
        return cursor.rowcount > 0

    def update_profile(
        self,
        user_id: int,
        username: str,
        first_name: str,
        last_name: str,
        picture: bytes | None,
        picture_type: str | None,
    ) -> UserRow | None:
        """Overwrite the profile fields and return the updated row, or ``None`` if unknown.

        Raises:
            UserExistsError: If the username belongs to another user.
        """
        with self._database.connect() as db:
            try:
                cursor = db.execute(
                    "UPDATE users SET username = ?, first_name = ?, last_name = ?, "
                    "picture = ?, picture_type = ? WHERE id = ?",
                    (username, first_name, last_name, picture, picture_type, user_id),
                )
            except sqlite3.IntegrityError:
                raise UserExistsError("username is already taken") from None
            db.commit()
            if cursor.rowcount == 0:
                return None
            row = db.execute(
                f"SELECT {_COLUMNS} FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return UserRow(*row)
