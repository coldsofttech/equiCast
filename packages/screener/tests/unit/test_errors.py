import pytest

import equicast_screener
from equicast_screener import _errors
from equicast_screener._errors import (
    InvalidPageError,
    InvalidRangeError,
    InvalidRefreshModeError,
    InvalidScopeError,
    InvalidSortError,
    InvalidThreadsError,
    InvalidTypeError,
    ScreenerDatabaseError,
    ScreenerError,
    ScreenerInputError,
)

INPUT_ERRORS = [
    InvalidTypeError,
    InvalidSortError,
    InvalidPageError,
    InvalidRangeError,
    InvalidRefreshModeError,
    InvalidScopeError,
    InvalidThreadsError,
]


def test_every_error_is_a_screener_error() -> None:
    assert issubclass(ScreenerInputError, ScreenerError)
    assert issubclass(ScreenerDatabaseError, ScreenerError)
    assert issubclass(ScreenerError, Exception)


@pytest.mark.parametrize("error", INPUT_ERRORS)
def test_input_errors_are_screener_input_errors(error: type[Exception]) -> None:
    assert issubclass(error, ScreenerInputError)


def test_input_errors_can_be_caught_as_value_errors() -> None:
    assert issubclass(ScreenerInputError, ValueError)


def test_database_errors_are_not_input_errors() -> None:
    assert not issubclass(ScreenerDatabaseError, ScreenerInputError)
    assert not issubclass(ScreenerDatabaseError, ValueError)


@pytest.mark.parametrize("error", [*INPUT_ERRORS, ScreenerDatabaseError])
def test_errors_carry_their_message(error: type[Exception]) -> None:
    with pytest.raises(ScreenerError, match="the message"):
        raise error("the message")


def test_every_error_has_a_description() -> None:
    classes = [
        getattr(_errors, name)
        for name in dir(_errors)
        if isinstance(getattr(_errors, name), type) and name.startswith(("Screener", "Invalid"))
    ]

    assert len(classes) == 10
    assert all(cls.__doc__ for cls in classes)


def test_the_base_error_is_exported_by_the_package() -> None:
    assert equicast_screener.ScreenerError is ScreenerError
