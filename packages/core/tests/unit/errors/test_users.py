from __future__ import annotations

import pytest

from equicast.errors import (
    AlreadyExistsError,
    AuthenticationError,
    EquiCastError,
    InvalidCredentialsError,
    NotFoundError,
    RecoveryNotSetError,
    TooManyAttemptsError,
    UnknownUserError,
    UserExistsError,
)
from equicast.errors import _users as module

KINDS = [
    (InvalidCredentialsError, AuthenticationError),
    (TooManyAttemptsError, AuthenticationError),
    (RecoveryNotSetError, NotFoundError),
    (UnknownUserError, NotFoundError),
    (UserExistsError, AlreadyExistsError),
]


@pytest.mark.parametrize(("error", "kind"), KINDS)
def test_each_error_has_its_kind(error: type[Exception], kind: type[Exception]) -> None:
    assert issubclass(error, kind)
    assert issubclass(error, EquiCastError)


@pytest.mark.parametrize(("error", "kind"), KINDS)
def test_each_error_is_caught_by_its_kind(error: type[Exception], kind: type[Exception]) -> None:
    with pytest.raises(kind):
        raise error("x")


@pytest.mark.parametrize(("error", "kind"), KINDS)
def test_no_error_belongs_to_another_kind(error: type[Exception], kind: type[Exception]) -> None:
    for _, other in KINDS:
        if other is not kind:
            assert not issubclass(error, other)


def test_the_user_errors_are_separate_from_each_other() -> None:
    errors = [error for error, _ in KINDS]
    for first in errors:
        for second in errors:
            assert issubclass(first, second) is (first is second)


@pytest.mark.parametrize(("error", "kind"), KINDS)
def test_the_message_is_kept_and_documented(error: type[Exception], kind: type[Exception]) -> None:
    assert str(error("user not found")) == "user not found"
    assert error.__doc__


def test_a_wrong_login_and_a_lock_are_both_authentication_failures() -> None:
    for error in (InvalidCredentialsError, TooManyAttemptsError):
        with pytest.raises(AuthenticationError):
            raise error("x")


def test_they_live_in_the_users_module() -> None:
    for error, _ in KINDS:
        assert getattr(module, error.__name__) is error
