"""Example package. Rename it to your project's import name."""

__version__ = "0.1.0"

from equicast.accounts import AccountStore
from equicast.db import default_db_path
from equicast.errors import (
    AccountExistsError,
    AlreadyExistsError,
    AuthenticationError,
    DatabaseError,
    EquiCastError,
    InvalidCredentialsError,
    NotFoundError,
    UnknownAccountError,
    UnknownUserError,
    UserExistsError,
    ValidationError,
)
from equicast.models import Account, User
from equicast.users import UserStore

__all__ = [
    "Account",
    "AccountExistsError",
    "AlreadyExistsError",
    "AuthenticationError",
    "DatabaseError",
    "EquiCastError",
    "AccountStore",
    "InvalidCredentialsError",
    "NotFoundError",
    "UnknownAccountError",
    "UnknownUserError",
    "User",
    "UserExistsError",
    "ValidationError",
    "UserStore",
    "__version__",
    "default_db_path",
]
