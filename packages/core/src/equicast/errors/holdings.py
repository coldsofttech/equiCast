"""Errors about holdings."""

from equicast.errors.base import AlreadyExistsError


class HoldingExistsError(AlreadyExistsError):
    """Raised when the account already holds this ticker."""
