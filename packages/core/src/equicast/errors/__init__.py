"""Errors raised by the library."""

from equicast.errors.accounts import AccountExistsError, UnknownAccountError
from equicast.errors.base import (
    AlreadyExistsError,
    AuthenticationError,
    DatabaseError,
    EquiCastError,
    NotFoundError,
    ValidationError,
)
from equicast.errors.holdings import HoldingExistsError
from equicast.errors.pies import PieExistsError
from equicast.errors.users import InvalidCredentialsError, UnknownUserError, UserExistsError

__all__ = [
    "AccountExistsError",
    "AlreadyExistsError",
    "AuthenticationError",
    "DatabaseError",
    "EquiCastError",
    "HoldingExistsError",
    "InvalidCredentialsError",
    "NotFoundError",
    "PieExistsError",
    "UnknownAccountError",
    "UnknownUserError",
    "UserExistsError",
    "ValidationError",
]
