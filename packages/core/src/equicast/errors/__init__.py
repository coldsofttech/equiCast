"""Errors raised by the library."""

from equicast.errors.accounts import AccountExistsError
from equicast.errors.users import InvalidCredentialsError, UnknownUserError, UserExistsError

__all__ = ["AccountExistsError", "InvalidCredentialsError", "UnknownUserError", "UserExistsError"]
