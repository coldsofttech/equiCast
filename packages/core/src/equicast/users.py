"""User accounts kept in a local SQLite database. It never prints or exits."""

import time
from pathlib import Path

from equicast.config import catalog
from equicast.db import Database, UserRepository, UserRow
from equicast.errors import (
    InvalidCredentialsError,
    RecoveryNotSetError,
    TooManyAttemptsError,
    UnknownUserError,
    ValidationError,
)
from equicast.models import User
from equicast.security import (
    QUESTION_SETS,
    check_choices,
    check_password,
    hash_answer,
    hash_password,
    new_salt,
    verify_answer,
    verify_password,
)

_UNKNOWN_SALT = b"\0" * 16
_RESET_FAILURES = 5
_RESET_LOCK_SECONDS = 300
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
        # Wrong-answer count and lock expiry per user, kept for the life of the process.
        self._resets: dict[int, tuple[int, float]] = {}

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

    def profiles(self) -> list[tuple[str, bytes | None, str | None]]:
        """Return each ``(username, picture, picture type)``, oldest account first."""
        return self._users.profiles()

    @staticmethod
    def recovery_questions() -> tuple[tuple[str, ...], ...]:
        """Return the security questions, one tuple per set; a user picks one from each."""
        return QUESTION_SETS

    def register(
        self, username: str, password: str, recovery: list[tuple[int, str]] | None = None
    ) -> User:
        """Create an account, with its security answers when given.

        ``recovery`` holds one ``(question index, answer)`` per question set.

        Raises:
            ValidationError: If the username is empty, the password is too short or the
                security answers are invalid.
            UserExistsError: If the username is already taken.
        """
        username = username.strip()
        if not username:
            raise ValidationError("username must not be empty")
        check_password(password)
        if recovery is not None:
            check_choices(recovery)
        salt = new_salt()
        user_id = self._users.add(username, salt, hash_password(password, salt))
        if recovery is not None:
            self._store_recovery(user_id, recovery)
        return User(id=user_id, username=username)

    def _store_recovery(self, user_id: int, recovery: list[tuple[int, str]]) -> None:
        self._users.set_recovery_answers(
            user_id, [(question, *hash_answer(answer)) for question, answer in recovery]
        )

    def recovery_choices(self, user_id: int) -> list[int]:
        """Return the question picked in each set, or an empty list if none were set.

        Raises:
            UnknownUserError: If no account has this id.
        """
        if self._users.find_by_id(user_id) is None:
            raise UnknownUserError("user not found")
        return [question for question, _, _ in self._users.recovery_answers(user_id)]

    def set_recovery(self, user_id: int, recovery: list[tuple[int, str]]) -> None:
        """Set or replace the security answers of an account.

        Raises:
            UnknownUserError: If no account has this id.
            ValidationError: If the security answers are invalid.
        """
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
            if failures >= _RESET_FAILURES:
                failures, locked_until = 0, time.monotonic() + _RESET_LOCK_SECONDS
            self._resets[row.id] = (failures, locked_until)
            raise InvalidCredentialsError("the answers do not match")
        self._resets.pop(row.id, None)
        return row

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
        self._replace_password(row, new_password)

    def _replace_password(self, row: UserRow, new_password: str) -> None:
        check_password(new_password)
        used = [(row.salt, row.password_hash), *self._users.password_history(row.id)]
        if any(verify_password(new_password, salt, hashed) for salt, hashed in used):
            raise ValidationError("new password must differ from your last 3 passwords")
        salt = new_salt()
        self._users.set_password(row.id, salt, hash_password(new_password, salt))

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
