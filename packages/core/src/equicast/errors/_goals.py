"""Errors about goals."""

from __future__ import annotations

from equicast.errors._base import NotFoundError


class UnknownGoalError(NotFoundError):
    """Raised when the user has no goal with this id."""
