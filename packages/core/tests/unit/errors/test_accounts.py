from __future__ import annotations

import pytest

from equicast.errors import (
    AccountExistsError,
    AlreadyExistsError,
    EquiCastError,
    NotFoundError,
    UnknownAccountError,
)
from equicast.errors import _accounts as module


def test_an_existing_account_is_an_already_exists_error() -> None:
    assert issubclass(AccountExistsError, AlreadyExistsError)
    assert issubclass(AccountExistsError, EquiCastError)
    assert not issubclass(AccountExistsError, NotFoundError)


def test_an_unknown_account_is_a_not_found_error() -> None:
    assert issubclass(UnknownAccountError, NotFoundError)
    assert issubclass(UnknownAccountError, EquiCastError)
    assert not issubclass(UnknownAccountError, AlreadyExistsError)


def test_they_are_different_errors() -> None:
    assert not issubclass(AccountExistsError, UnknownAccountError)
    assert not issubclass(UnknownAccountError, AccountExistsError)


@pytest.mark.parametrize("error", [AccountExistsError, UnknownAccountError])
def test_the_message_is_kept_and_documented(error: type[Exception]) -> None:
    assert str(error("account not found")) == "account not found"
    assert error.__doc__


def test_they_can_be_caught_by_their_kind() -> None:
    with pytest.raises(AlreadyExistsError):
        raise AccountExistsError("x")
    with pytest.raises(NotFoundError):
        raise UnknownAccountError("x")


def test_they_live_in_the_accounts_module() -> None:
    assert module.AccountExistsError is AccountExistsError
    assert module.UnknownAccountError is UnknownAccountError
