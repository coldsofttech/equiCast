"""Reading numbers as broker exports write them."""

from __future__ import annotations

from decimal import Decimal

import pytest

from equicast.integrations._number import _to_decimal


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1,234.56", "1234.56"),
        ("1.234,56", "1234.56"),
        ("1 234,56", "1234.56"),
        ("1,234,567", "1234567"),
        ("1.234.567", "1234567"),
        ("12,5", "12.5"),
        ("1.234", "1.234"),
        ("-3", "-3"),
        ("(12.50)", "-12.50"),
        ("1e-5", "0.00001"),
    ],
)
def test_numbers_are_read_exactly(text: str, expected: str) -> None:
    assert _to_decimal(text) == Decimal(expected)


@pytest.mark.parametrize("text", ["abc", "1,234", "1,23,4", "", "1..2"])
def test_unreadable_or_ambiguous_numbers_are_refused(text: str) -> None:
    with pytest.raises(ValueError, match=r"not a number|ambiguous"):
        _to_decimal(text)


def test_infinity_and_nan_are_returned_for_the_caller_to_refuse() -> None:
    assert not _to_decimal("inf").is_finite()
    assert not _to_decimal("nan").is_finite()
