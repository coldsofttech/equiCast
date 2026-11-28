"""User accounts kept in a local SQLite database. It never prints or exits."""

from pathlib import Path

from equicast.db import Database, UserRepository, UserRow
from equicast.errors import InvalidCredentialsError, UnknownUserError
from equicast.models import User
from equicast.security import (
    check_password,
    hash_password,
    new_salt,
    verify_password,
)

_UNKNOWN_SALT = b"\0" * 16
MAX_PICTURE_BYTES = 1_000_000
PICTURE_TYPES = ("image/png", "image/jpeg", "image/webp")


def _user(row: UserRow) -> User:
    return User(
        id=row.id,
        username=row.username,
        first_name=row.first_name,
        last_name=row.last_name,
        picture=row.picture,
        picture_type=row.picture_type,
    )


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
        return _user(row)

    def update_profile(
        self,
        user_id: int,
        username: str,
        first_name: str,
        last_name: str,
        picture: bytes | None,
        picture_type: str | None,
    ) -> User:
        """Change the names, username and picture of an account.

        Raises:
            ValueError: If the username is empty, or the picture is too large or not an image.
            UserExistsError: If the username is taken by another account.
            UnknownUserError: If no account has this id.
        """
        username = username.strip()
        if not username:
            raise ValueError("username must not be empty")
        if picture is not None:
            if picture_type not in PICTURE_TYPES:
                raise ValueError("picture must be a PNG, JPEG or WebP image")
            if len(picture) > MAX_PICTURE_BYTES:
                raise ValueError("picture is too large")
        else:
            picture_type = None
        row = self._users.update_profile(
            user_id, username, first_name.strip(), last_name.strip(), picture, picture_type
        )
        if row is None:
            raise UnknownUserError("user not found")
        return _user(row)
