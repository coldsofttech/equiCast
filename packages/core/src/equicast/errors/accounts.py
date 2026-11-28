"""Errors about investment accounts."""

from equicast.errors.base import AlreadyExistsError, NotFoundError


class AccountExistsError(AlreadyExistsError):
    """Raised when the user already has an account with this name."""


class UnknownAccountError(NotFoundError):
    """Raised when the user has no account with this id."""
