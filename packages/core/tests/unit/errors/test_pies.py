from __future__ import annotations

import pytest

from equicast.errors import AlreadyExistsError, EquiCastError, NotFoundError, PieExistsError
from equicast.errors import _pies as module


def test_an_existing_pie_is_an_already_exists_error() -> None:
    assert issubclass(PieExistsError, AlreadyExistsError)
    assert issubclass(PieExistsError, EquiCastError)
    assert not issubclass(PieExistsError, NotFoundError)


def test_the_message_is_kept_and_documented() -> None:
    assert str(PieExistsError("this account already has a pie with this name")) == (
        "this account already has a pie with this name"
    )
    assert PieExistsError.__doc__


def test_it_can_be_caught_by_its_kind() -> None:
    with pytest.raises(AlreadyExistsError):
        raise PieExistsError("x")


def test_it_lives_in_the_pies_module() -> None:
    assert module.PieExistsError is PieExistsError
