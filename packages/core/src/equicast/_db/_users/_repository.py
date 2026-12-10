"""Reads and writes of the ``users`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog
from equicast._db._users._lookups import _LookupsPart

if TYPE_CHECKING:
    from equicast._db._users._rows import UserRow

    pass


_PASSWORD_HISTORY: int = catalog._section("password", catalog._USERS)["history"]


class UserRepository(_LookupsPart):
    """Store and look up user rows."""

    def delete(self, user_id: int) -> bool:
        """Remove the user and return whether one existed."""
        from sqlalchemy import delete

        from equicast._db._goals._cleanup import _delete_for_user as _delete_goals
        from equicast._db._watchlists._cleanup import _delete_for_user
        from equicast._db.models import (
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
            _delete_for_user(session, user_id)
            _delete_goals(session, user_id)
            result = session.execute(delete(UserTable).where(UserTable.id == user_id))
            session.commit()
            return int(getattr(result, "rowcount", 0)) > 0

    def recovery_answers(self, user_id: int) -> list[tuple[int, bytes, bytes]]:
        """Return the ``(question, salt, hash)`` of each answer, in question set order."""
        from sqlalchemy import select

        from equicast._db.models import RecoveryAnswerTable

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

        from equicast._db.models import RecoveryAnswerTable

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

        from equicast._db.models import PasswordHistoryTable

        with self._database.session() as session:
            rows = session.execute(
                select(PasswordHistoryTable.salt, PasswordHistoryTable.password_hash)
                .where(PasswordHistoryTable.user_id == user_id)
                .order_by(PasswordHistoryTable.id.desc())
            )
            return [(salt, password_hash) for salt, password_hash in rows]

    def set_password(
        self, user_id: int, salt: bytes, password_hash: bytes, keep: int = _PASSWORD_HISTORY
    ) -> bool:
        """Replace the password, remembering the old one; return whether the user exists.

        Only the last ``keep`` replaced passwords are remembered.
        """
        from sqlalchemy import delete, select

        from equicast._db.models import PasswordHistoryTable, UserTable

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

        from equicast._db._users._rows import _user_row
        from equicast._db.models import UserTable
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
            return _user_row(user)
