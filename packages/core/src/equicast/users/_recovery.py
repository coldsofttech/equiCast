from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db import UserRepository, UserRow


class _RecoveryMixin:
    """Security questions and the forgotten password flow of ``_UserStore``."""

    _users: UserRepository
    # Wrong-answer count and lock expiry per user, kept for the life of the process.
    _resets: dict[int, tuple[int, float]]

    if TYPE_CHECKING:

        def _replace_password(self, row: UserRow, new_password: str) -> None: ...

    @staticmethod
    def recovery_questions() -> tuple[tuple[str, ...], ...]:
        """Return the security questions, one tuple per set; a user picks one from each."""
        from equicast._security import QUESTION_SETS

        return QUESTION_SETS

    def _store_recovery(self, user_id: int, recovery: list[tuple[int, str]]) -> None:
        from equicast._security import hash_answer

        self._users.set_recovery_answers(
            user_id, [(question, *hash_answer(answer)) for question, answer in recovery]
        )

    def recovery_choices(self, user_id: int) -> list[int]:
        """Return the question picked in each set, or an empty list if none were set.

        Raises:
            UnknownUserError: If no account has this id.
        """
        from equicast.errors import UnknownUserError

        if self._users.find_by_id(user_id) is None:
            raise UnknownUserError("user not found")
        return [question for question, _, _ in self._users.recovery_answers(user_id)]

    def set_recovery(self, user_id: int, recovery: list[tuple[int, str]]) -> None:
        """Set or replace the security answers of an account.

        Raises:
            UnknownUserError: If no account has this id.
            ValidationError: If the security answers are invalid.
        """
        from equicast._security import check_choices
        from equicast.errors import UnknownUserError

        if self._users.find_by_id(user_id) is None:
            raise UnknownUserError("user not found")
        check_choices(recovery)
        self._store_recovery(user_id, recovery)

    def recovery_questions_for(self, username: str) -> list[str]:
        """Return the questions an account picked, for the forgotten password screen.

        Raises:
            UnknownUserError: If the username is unknown.
            RecoveryNotSetError: If the account has no security answers.
        """
        from equicast._security import QUESTION_SETS
        from equicast.errors import RecoveryNotSetError, UnknownUserError

        row = self._users.find(username.strip())
        if row is None:
            raise UnknownUserError("user not found")
        answers = self._users.recovery_answers(row.id)
        if not answers:
            raise RecoveryNotSetError("this account has no security questions")
        return [QUESTION_SETS[number][question] for number, (question, _, _) in enumerate(answers)]

    def verify_recovery(self, username: str, answers: list[str]) -> None:
        """Check the security answers of an account without changing anything.

        Answers ignore case and surrounding spaces. Wrong attempts count towards the same lock as
        ``reset_password``: after 5 the account is locked for 5 minutes.

        Raises:
            UnknownUserError: If the username is unknown.
            RecoveryNotSetError: If the account has no security answers.
            TooManyAttemptsError: If the reset is locked.
            InvalidCredentialsError: If any answer is wrong.
        """
        self._verified_user(username, answers)

    def reset_password(self, username: str, answers: list[str], new_password: str) -> None:
        """Replace a forgotten password once every security answer matches.

        The answers are checked again here, so a reset never relies on an earlier check.

        Raises:
            UnknownUserError: If the username is unknown.
            RecoveryNotSetError: If the account has no security answers.
            TooManyAttemptsError: If the reset is locked.
            InvalidCredentialsError: If any answer is wrong.
            ValidationError: If the new password is too short, or is the current password or
                one of the last three it replaced.
        """
        self._replace_password(self._verified_user(username, answers), new_password)

    def _verified_user(self, username: str, answers: list[str]) -> UserRow:
        import time

        from equicast._config import _catalog as catalog
        from equicast._security import verify_answer
        from equicast.errors import (
            InvalidCredentialsError,
            RecoveryNotSetError,
            TooManyAttemptsError,
            UnknownUserError,
        )

        row = self._users.find(username.strip())
        if row is None:
            raise UnknownUserError("user not found")
        stored = self._users.recovery_answers(row.id)
        if not stored:
            raise RecoveryNotSetError("this account has no security questions")
        failures, locked_until = self._resets.get(row.id, (0, 0.0))
        if locked_until > time.monotonic():
            raise TooManyAttemptsError("too many wrong answers; try again in a few minutes")
        # Check every answer so a wrong one takes as long as a right one.
        matches = [
            verify_answer(answer, salt, answer_hash)
            for answer, (_, salt, answer_hash) in zip(answers, stored, strict=False)
        ]
        if len(answers) != len(stored) or not all(matches):
            failures += 1
            reset = catalog._section("password_reset", catalog._USERS)
            if failures >= reset["max_failures"]:
                failures, locked_until = 0, time.monotonic() + reset["lock_seconds"]
            self._resets[row.id] = (failures, locked_until)
            raise InvalidCredentialsError("the answers do not match")
        self._resets.pop(row.id, None)
        return row
