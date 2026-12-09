"""Tests for the password models."""

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    PasswordChange,
)


def test_a_password_change_needs_both_passwords_within_the_limit() -> None:
    PasswordChange(current_password="c" * 200, new_password="n" * 200)
    for data in (
        {"current_password": "c" * 201, "new_password": "n"},
        {"current_password": "c", "new_password": "n" * 201},
        {"current_password": "c"},
        {},
    ):
        with pytest.raises(ValidationError):
            PasswordChange(**data)
