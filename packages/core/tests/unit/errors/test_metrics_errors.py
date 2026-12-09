import pytest

import equicast.errors
from equicast.errors import _metrics as errors
from equicast.errors._base import EquiCastError
from equicast.errors._metrics import MetricsError, MetricsInputError


def test_the_base_error_is_an_exception() -> None:
    assert issubclass(MetricsError, EquiCastError)


def test_the_input_error_is_a_metrics_error() -> None:
    assert issubclass(MetricsInputError, MetricsError)


def test_the_input_error_is_also_a_value_error() -> None:
    assert issubclass(MetricsInputError, ValueError)


def test_the_base_error_is_not_a_value_error() -> None:
    assert not issubclass(MetricsError, ValueError)


def test_the_message_is_kept() -> None:
    assert str(MetricsInputError("years must be at least 1, got 0")) == (
        "years must be at least 1, got 0"
    )


def test_an_input_error_is_caught_as_the_base_error() -> None:
    with pytest.raises(MetricsError):
        raise MetricsInputError("bad")


def test_an_input_error_is_caught_as_a_value_error() -> None:
    with pytest.raises(ValueError, match="bad"):
        raise MetricsInputError("bad")


def test_the_errors_package_exports_both_errors() -> None:
    assert equicast.errors.MetricsError is errors.MetricsError
    assert equicast.errors.MetricsInputError is errors.MetricsInputError
