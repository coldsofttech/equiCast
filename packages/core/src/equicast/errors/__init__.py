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
from equicast.errors.users import (
    InvalidCredentialsError,
    RecoveryNotSetError,
    TooManyAttemptsError,
    UnknownUserError,
    UserExistsError,
)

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
    "RecoveryNotSetError",
    "TooManyAttemptsError",
    "UnknownAccountError",
    "UnknownUserError",
    "UserExistsError",
    "ValidationError",
]
