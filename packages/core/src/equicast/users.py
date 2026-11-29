"""User accounts kept in a local SQLite database. It never prints or exits."""

from pathlib import Path

from equicast.config import catalog
from equicast.db import Database, UserRepository, UserRow
from equicast.errors import InvalidCredentialsError, UnknownUserError, ValidationError
from equicast.models import User
from equicast.security import (
    check_password,
    hash_password,
    new_salt,
    verify_password,
)

_UNKNOWN_SALT = b"\0" * 16
_PICTURE = catalog.section("picture")
MAX_PICTURE_BYTES: int = _PICTURE["max_bytes"]
PICTURE_TYPES: tuple[str, ...] = tuple(_PICTURE["types"])


def user_from_row(row: UserRow) -> User:
    return User(
        id=row.id,
        username=row.username,
        first_name=row.first_name,
        last_name=row.last_name,
        picture=row.picture,
        picture_type=row.picture_type,
        currency=row.currency,
        transaction_type=row.transaction_type,
        tax_residency=row.tax_residency,
        income_tax_band=row.income_tax_band,
        news_days=row.news_days,
        market_provider=row.market_provider,
        live_refresh_minutes=row.live_refresh_minutes,
        default_period=row.default_period,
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

    def usernames(self) -> list[str]:
        """Return every username, oldest account first."""
        return self._users.usernames()

    def register(self, username: str, password: str) -> User:
        """Create an account.

        Raises:
            ValidationError: If the username is empty or the password is too short.
            UserExistsError: If the username is already taken.
        """
        username = username.strip()
        if not username:
            raise ValidationError("username must not be empty")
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
        return user_from_row(row)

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
            ValidationError: If the username is empty, or the picture is too large or not an image.
            UserExistsError: If the username is taken by another account.
            UnknownUserError: If no account has this id.
        """
        username = username.strip()
        if not username:
            raise ValidationError("username must not be empty")
        if picture is not None:
            if picture_type not in PICTURE_TYPES:
                raise ValidationError("picture must be a PNG, JPEG or WebP image")
            if len(picture) > MAX_PICTURE_BYTES:
                raise ValidationError("picture is too large")
        else:
            picture_type = None
        row = self._users.update_profile(
            user_id, username, first_name.strip(), last_name.strip(), picture, picture_type
        )
        if row is None:
            raise UnknownUserError("user not found")
        return user_from_row(row)

    def change_password(self, user_id: int, current_password: str, new_password: str) -> None:
        """Replace the password of an account after checking the current one.

        Raises:
            UnknownUserError: If no account has this id.
            InvalidCredentialsError: If the current password is wrong.
            ValidationError: If the new password is too short, or is the current password or
                one of the last three it replaced.
        """
        row = self._users.find_by_id(user_id)
        if row is None:
            raise UnknownUserError("user not found")
        if not verify_password(current_password, row.salt, row.password_hash):
            raise InvalidCredentialsError("invalid password")
        check_password(new_password)
        used = [(row.salt, row.password_hash), *self._users.password_history(user_id)]
        if any(verify_password(new_password, salt, hashed) for salt, hashed in used):
            raise ValidationError("new password must differ from your last 3 passwords")
        salt = new_salt()
        self._users.set_password(user_id, salt, hash_password(new_password, salt))

    def delete_account(self, user_id: int, password: str) -> None:
        """Permanently remove an account after checking its password.

        Raises:
            UnknownUserError: If no account has this id.
            InvalidCredentialsError: If the password is wrong.
        """
        row = self._users.find_by_id(user_id)
        if row is None:
            raise UnknownUserError("user not found")
        if not verify_password(password, row.salt, row.password_hash):
            raise InvalidCredentialsError("invalid password")
        self._users.delete(user_id)
