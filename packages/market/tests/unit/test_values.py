import math
from decimal import Decimal
from typing import Any

import pytest

from equicast_market._values import _number, _text


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, 1.0),
        (0, 0.0),
        (-5, -5.0),
        (1.5, 1.5),
        (0.0, 0.0),
        (-2.25, -2.25),
        (10**20, 1e20),
        (1e-9, 1e-9),
    ],
)
def test_number_returns_a_float(value: Any, expected: float) -> None:
    result = _number(value)
    assert result == expected
    assert isinstance(result, float)


def test_number_turns_an_int_into_a_float() -> None:
    assert type(_number(3)) is float


def test_number_keeps_infinity() -> None:
    assert _number(math.inf) == math.inf
    assert _number(-math.inf) == -math.inf


def test_number_refuses_nan() -> None:
    assert _number(math.nan) is None
    assert _number(float("nan")) is None


@pytest.mark.parametrize("value", [True, False])
def test_number_refuses_booleans(value: bool) -> None:
    assert _number(value) is None


@pytest.mark.parametrize(
    "value",
    [None, "1.5", "", "abc", b"1", [1], (1,), {"a": 1}, object(), Decimal("1.5"), 1 + 2j],
)
def test_number_refuses_other_types(value: Any) -> None:
    assert _number(value) is None


def test_number_keeps_zero_distinct_from_missing() -> None:
    assert _number(0) == 0.0
    assert _number(0) is not None


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("hello", "hello"),
        ("  padded  ", "padded"),
        ("\tTabbed\n", "Tabbed"),
        ("inner  space", "inner  space"),
        ("", ""),
        ("   ", ""),
        ("\n", ""),
        ("ünïcödé", "ünïcödé"),
    ],
)
def test_text_returns_stripped_text(value: str, expected: str) -> None:
    assert _text(value) == expected


@pytest.mark.parametrize(
    "value", [None, 1, 1.5, True, b"bytes", ["a"], ("a",), {"a": "b"}, object()]
)
def test_text_gives_empty_string_for_other_types(value: Any) -> None:
    assert _text(value) == ""


def test_text_subclass_of_str_is_text() -> None:
    class Name(str):
        __slots__ = ()

    assert _text(Name("  x ")) == "x"
