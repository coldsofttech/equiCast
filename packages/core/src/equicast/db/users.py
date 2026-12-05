"""Reads and writes of the ``users`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from equicast.config import catalog

if TYPE_CHECKING:
    from equicast.db.database import Database
    from equicast.db.models import UserTable

PASSWORD_HISTORY: int = catalog.section("password", catalog.USERS)["history"]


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
    live_refresh_minutes: int = 5
    default_period: str = "MAX"
    guid: str = ""
    screener_show_all: bool = False


def user_row(user: UserTable) -> UserRow:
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
        user.live_refresh_minutes,
        user.default_period,
        user.guid,
        user.screener_show_all,
    )


class UserRepository:
    """Store and look up user rows."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def any(self) -> bool:
        """Return whether any user exists."""
        from sqlalchemy import select

        from equicast.db.models import UserTable

        with self._database.session() as session:
            return session.scalar(select(UserTable.id).limit(1)) is not None

    def usernames(self) -> list[str]:
        """Return every username, oldest account first."""
        from sqlalchemy import select

        from equicast.db.models import UserTable

        with self._database.session() as session:
            return list(session.scalars(select(UserTable.username).order_by(UserTable.id)))

    def profiles(self) -> list[tuple[str, bytes | None, str | None]]:
        """Return each ``(username, picture, picture type)``, oldest account first."""
        from sqlalchemy import select

        from equicast.db.models import UserTable

        with self._database.session() as session:
            rows = session.execute(
                select(UserTable.username, UserTable.picture, UserTable.picture_type).order_by(
                    UserTable.id
                )
            )
            return [(username, picture, picture_type) for username, picture, picture_type in rows]

    def add(self, username: str, salt: bytes, password_hash: bytes) -> int:
        """Insert a user and return its id.

        Raises:
            UserExistsError: If the username is already taken.
        """
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import UserTable
        from equicast.errors import UserExistsError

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
        from sqlalchemy import select

        from equicast.db.models import UserTable

        with self._database.session() as session:
            user = session.scalar(select(UserTable).where(UserTable.username == username))
            return user_row(user) if user else None

    def guids(self) -> list[str]:
        """Return every user's cache GUID, oldest account first."""
        from sqlalchemy import select

        from equicast.db.models import UserTable

        with self._database.session() as session:
            return list(session.scalars(select(UserTable.guid).order_by(UserTable.id)))

    def guid_of(self, user_id: int) -> str | None:
        """Return the GUID that names this user's cache folders, or ``None`` if there is no user."""
        from sqlalchemy import select

        from equicast.db.models import UserTable

        with self._database.session() as session:
            return session.scalar(select(UserTable.guid).where(UserTable.id == user_id))

    def id_of_guid(self, guid: str) -> int | None:
        """Return the id of the user whose cache GUID this is, or ``None`` if there is none."""
        from sqlalchemy import select

        from equicast.db.models import UserTable

        with self._database.session() as session:
            return session.scalar(select(UserTable.id).where(UserTable.guid == guid))

    def find_by_id(self, user_id: int) -> UserRow | None:
        """Return the user with this id, or ``None``."""
        from equicast.db.models import UserTable

        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            return user_row(user) if user else None

    def delete(self, user_id: int) -> bool:
        """Remove the user and return whether one existed."""
        from sqlalchemy import delete

        from equicast.db.models import (
            AccountTable,
            PasswordHistoryTable,
            RecoveryAnswerTable,
            ScopeRuleTable,
            UserTable,
        )

        with self._database.session() as session:
            session.execute(delete(AccountTable).where(AccountTable.user_id == user_id))
            session.execute(
                delete(PasswordHistoryTable).where(PasswordHistoryTable.user_id == user_id)
            )
            session.execute(
                delete(RecoveryAnswerTable).where(RecoveryAnswerTable.user_id == user_id)
            )
            session.execute(delete(ScopeRuleTable).where(ScopeRuleTable.user_id == user_id))
            result = session.execute(delete(UserTable).where(UserTable.id == user_id))
            session.commit()
            return int(getattr(result, "rowcount", 0)) > 0

    def recovery_answers(self, user_id: int) -> list[tuple[int, bytes, bytes]]:
        """Return the ``(question, salt, hash)`` of each answer, in question set order."""
        from sqlalchemy import select

        from equicast.db.models import RecoveryAnswerTable

        with self._database.session() as session:
            rows = session.execute(
                select(
                    RecoveryAnswerTable.question,
                    RecoveryAnswerTable.salt,
                    RecoveryAnswerTable.answer_hash,
                )
                .where(RecoveryAnswerTable.user_id == user_id)
                .order_by(RecoveryAnswerTable.question_set)
            )
            return [(question, salt, answer_hash) for question, salt, answer_hash in rows]

    def set_recovery_answers(self, user_id: int, answers: list[tuple[int, bytes, bytes]]) -> None:
        """Replace the answers with ``(question, salt, hash)`` rows, one per question set."""
        from sqlalchemy import delete

        from equicast.db.models import RecoveryAnswerTable

        with self._database.session() as session:
            session.execute(
                delete(RecoveryAnswerTable).where(RecoveryAnswerTable.user_id == user_id)
            )
            session.add_all(
                RecoveryAnswerTable(
                    user_id=user_id,
                    question_set=question_set,
                    question=question,
                    salt=salt,
                    answer_hash=answer_hash,
                )
                for question_set, (question, salt, answer_hash) in enumerate(answers)
            )
            session.commit()

    def password_history(self, user_id: int) -> list[tuple[bytes, bytes]]:
        """Return the ``(salt, hash)`` of the passwords this user replaced, newest first."""
        from sqlalchemy import select

        from equicast.db.models import PasswordHistoryTable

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
        from sqlalchemy import delete, select

        from equicast.db.models import PasswordHistoryTable, UserTable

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
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import UserTable
        from equicast.errors import UserExistsError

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
            return user_row(user)
