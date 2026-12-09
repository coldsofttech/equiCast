"""Tests for the account recovery models."""

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    RecoveryStatusResponse,
    RecoveryUpdate,
)

CHOICES = [{"question": i, "answer": "a"} for i in (0, 1, 2)]


def test_a_recovery_update_needs_exactly_three_choices() -> None:
    assert len(RecoveryUpdate(recovery=CHOICES).recovery) == 3  # type: ignore[arg-type]
    for count in (0, 2, 4):
        with pytest.raises(ValidationError):
            RecoveryUpdate(recovery=[CHOICES[0]] * count)  # type: ignore[list-item]


def test_the_recovery_status_is_a_list_of_positions() -> None:
    assert RecoveryStatusResponse(questions=[0, 1, 2]).questions == [0, 1, 2]
    assert RecoveryStatusResponse(questions=[]).questions == []
    with pytest.raises(ValidationError):
        RecoveryStatusResponse(questions=["x"])  # type: ignore[list-item]
