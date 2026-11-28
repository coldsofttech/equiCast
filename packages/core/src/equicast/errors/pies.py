"""Errors about pies."""

from equicast.errors.base import AlreadyExistsError


class PieExistsError(AlreadyExistsError):
    """Raised when the account already has a pie with this name."""
