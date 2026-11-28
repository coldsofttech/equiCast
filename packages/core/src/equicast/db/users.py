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
                "SELECT id, username, salt, password_hash, first_name, last_name, "
                "picture, picture_type FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        return UserRow(*row) if row else None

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
                "SELECT id, username, salt, password_hash, first_name, last_name, "
                "picture, picture_type FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return UserRow(*row)
