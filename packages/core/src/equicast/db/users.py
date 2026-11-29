"""Reads and writes of the ``users`` table."""

from typing import NamedTuple

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from equicast.db.database import Database
from equicast.db.models import AccountTable, PasswordHistoryTable, UserTable
from equicast.errors import UserExistsError

PASSWORD_HISTORY = 3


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
    news_days: int = 30
    market_provider: str = "yahoo_finance"


def _row(user: UserTable) -> UserRow:
    return UserRow(
        user.id,
        user.username,
        user.salt,
        user.password_hash,
        user.first_name,
        user.last_name,
        user.picture,
        user.picture_type,
        user.currency,
        user.transaction_type,
        user.tax_residency,
        user.income_tax_band,
        user.news_days,
        user.market_provider,
    )


class UserRepository:
    """Store and look up user rows."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def any(self) -> bool:
        """Return whether any user exists."""
        with self._database.session() as session:
            return session.scalar(select(UserTable.id).limit(1)) is not None

    def add(self, username: str, salt: bytes, password_hash: bytes) -> int:
        """Insert a user and return its id.

        Raises:
            UserExistsError: If the username is already taken.
        """
        user = UserTable(username=username, salt=salt, password_hash=password_hash)
        with self._database.session() as session:
            session.add(user)
            try:
                session.commit()
            except IntegrityError:
                raise UserExistsError("username is already taken") from None
            return user.id

    def find(self, username: str) -> UserRow | None:
        """Return the user with this username, or ``None``."""
        with self._database.session() as session:
            user = session.scalar(select(UserTable).where(UserTable.username == username))
            return _row(user) if user else None

    def find_by_id(self, user_id: int) -> UserRow | None:
        """Return the user with this id, or ``None``."""
        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            return _row(user) if user else None

    def update_settings(
        self,
        user_id: int,
        currency: str,
        transaction_type: str,
        tax_residency: str,
        income_tax_band: str,
        news_days: int,
        market_provider: str,
    ) -> UserRow | None:
        """Overwrite the settings and return the updated row, or ``None`` if unknown."""
        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            if user is None:
                return None
            user.currency = currency
            user.transaction_type = transaction_type
            user.tax_residency = tax_residency
            user.income_tax_band = income_tax_band
            user.news_days = news_days
            user.market_provider = market_provider
            session.commit()
            return _row(user)

    def delete(self, user_id: int) -> bool:
        """Remove the user and return whether one existed."""
        with self._database.session() as session:
            session.execute(delete(AccountTable).where(AccountTable.user_id == user_id))
            session.execute(
                delete(PasswordHistoryTable).where(PasswordHistoryTable.user_id == user_id)
            )
            result = session.execute(delete(UserTable).where(UserTable.id == user_id))
            session.commit()
            return result.rowcount > 0

    def password_history(self, user_id: int) -> list[tuple[bytes, bytes]]:
        """Return the ``(salt, hash)`` of the passwords this user replaced, newest first."""
        with self._database.session() as session:
            rows = session.execute(
                select(PasswordHistoryTable.salt, PasswordHistoryTable.password_hash)
                .where(PasswordHistoryTable.user_id == user_id)
                .order_by(PasswordHistoryTable.id.desc())
            )
            return [(salt, password_hash) for salt, password_hash in rows]

    def set_password(
        self, user_id: int, salt: bytes, password_hash: bytes, keep: int = PASSWORD_HISTORY
    ) -> bool:
        """Replace the password, remembering the old one; return whether the user exists.

        Only the last ``keep`` replaced passwords are remembered.
        """
        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            if user is None:
                return False
            session.add(
                PasswordHistoryTable(
                    user_id=user_id, salt=user.salt, password_hash=user.password_hash
                )
            )
            session.flush()
            stale = (
                select(PasswordHistoryTable.id)
                .where(PasswordHistoryTable.user_id == user_id)
                .order_by(PasswordHistoryTable.id.desc())
                .offset(keep)
            )
            session.execute(
                delete(PasswordHistoryTable).where(
                    PasswordHistoryTable.id.in_(stale.scalar_subquery())
                )
            )
            user.salt = salt
            user.password_hash = password_hash
            session.commit()
            return True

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
        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            if user is None:
                return None
            user.username = username
            user.first_name = first_name
            user.last_name = last_name
            user.picture = picture
            user.picture_type = picture_type
            try:
                session.commit()
            except IntegrityError:
                raise UserExistsError("username is already taken") from None
            return _row(user)
