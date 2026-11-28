"""Errors about users."""

from equicast.errors.base import AlreadyExistsError, AuthenticationError, NotFoundError


class InvalidCredentialsError(AuthenticationError):
    """Raised when the username or password is wrong."""


class UserExistsError(AlreadyExistsError):
    """Raised when the username is already taken."""


class UnknownUserError(NotFoundError):
    """Raised when no account has the given id."""
