"""User accounts kept in a local SQLite database. It never prints or exits."""

from pathlib import Path

from equicast.db import Database, UserRepository
from equicast.errors import InvalidCredentialsError
from equicast.models import User
from equicast.security import (
    check_password,
    hash_password,
    new_salt,
    verify_password,
)

_UNKNOWN_SALT = b"\0" * 16


class UserStore:
    """Register and verify users, creating the database on first use."""

    def __init__(self, path: Path | None = None) -> None:
        self._database = Database(path)
        self._users = UserRepository(self._database)

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._database.path

    def has_users(self) -> bool:
        """Return whether any account exists."""
        return self._users.any()

    def register(self, username: str, password: str) -> User:
        """Create an account.

        Raises:
            ValueError: If the username is empty or the password is too short.
            UserExistsError: If the username is already taken.
        """
        username = username.strip()
        if not username:
            raise ValueError("username must not be empty")
        check_password(password)
        salt = new_salt()
        user_id = self._users.add(username, salt, hash_password(password, salt))
        return User(id=user_id, username=username)

    def authenticate(self, username: str, password: str) -> User:
        """Return the user whose credentials match.

        Raises:
            InvalidCredentialsError: If the username is unknown or the password is wrong.
        """
        row = self._users.find(username.strip())
        if row is None:
            # Hash anyway so an unknown username takes as long as a wrong password.
            hash_password(password, _UNKNOWN_SALT)
            raise InvalidCredentialsError("invalid username or password")
        if not verify_password(password, row.salt, row.password_hash):
            raise InvalidCredentialsError("invalid username or password")
        return User(id=row.id, username=row.username)
