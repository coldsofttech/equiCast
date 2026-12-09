"""Errors about users."""

from __future__ import annotations

from equicast.errors._base import AlreadyExistsError, AuthenticationError, NotFoundError


class InvalidCredentialsError(AuthenticationError):
    """Raised when the username or password is wrong."""


class RecoveryNotSetError(NotFoundError):
    """Raised when an account has no security questions to reset its password with."""


class TooManyAttemptsError(AuthenticationError):
    """Raised when a password reset is locked after too many wrong answers."""


class UserExistsError(AlreadyExistsError):
    """Raised when the username is already taken."""


class UnknownUserError(NotFoundError):
    """Raised when no account has the given id."""


class NotLoggedInError(AuthenticationError):
    """Raised when a session is used after it was logged out."""
