"""Tests for the checks of a transaction's values."""

from __future__ import annotations

from typing import Any

import pytest

from equicast.errors import ValidationError
from equicast.transactions._validation import _validate


def test_valid_values_are_normalised() -> None:
    assert _validate("2024-01-02", " buy ", 1, 1, None) == ("2024-01-02", "BUY")


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("nope", "buy", 1, 1, None), "YYYY-MM-DD"),
        (("2999-01-01", "buy", 1, 1, None), "future"),
        (("2024-01-02", "hold", 1, 1, None), "buy or sell"),
        (("2024-01-02", "buy", 0, 1, None), "shares"),
        (("2024-01-02", "buy", 1, 0, None), "price"),
        (("2024-01-02", "buy", 1, 1, 0), "FX rate"),
    ],
)
def test_invalid_values_are_rejected(args: tuple[Any, ...], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        _validate(*args)
