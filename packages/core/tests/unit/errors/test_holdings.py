from __future__ import annotations

import pytest

from equicast.errors import AlreadyExistsError, EquiCastError, HoldingExistsError, NotFoundError
from equicast.errors import _holdings as module


def test_an_existing_holding_is_an_already_exists_error() -> None:
    assert issubclass(HoldingExistsError, AlreadyExistsError)
    assert issubclass(HoldingExistsError, EquiCastError)
    assert not issubclass(HoldingExistsError, NotFoundError)


def test_the_message_is_kept_and_documented() -> None:
    assert str(HoldingExistsError("this account already holds this ticker")) == (
        "this account already holds this ticker"
    )
    assert HoldingExistsError.__doc__


def test_it_can_be_caught_by_its_kind() -> None:
    with pytest.raises(AlreadyExistsError):
        raise HoldingExistsError("x")


def test_it_lives_in_the_holdings_module() -> None:
    assert module.HoldingExistsError is HoldingExistsError
