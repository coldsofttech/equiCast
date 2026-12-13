"""Tests for the risk models."""

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import RiskResponse


def test_not_rated_needs_no_figures() -> None:
    found = RiskResponse(level=None, name="Not rated", reason="no_history")
    assert (found.volatility, found.window, found.limited_data) == (None, None, False)


def test_reason_is_limited_to_the_known_ones() -> None:
    with pytest.raises(ValidationError):
        RiskResponse(level=None, name="Not rated", reason="because")  # type: ignore[arg-type]
