"""Example package. Rename it to your project's import name."""

__version__ = "0.1.0"

from equicast.accounts import AccountStore
from equicast.db import default_db_path
from equicast.errors import (
    AccountExistsError,
    InvalidCredentialsError,
    UnknownUserError,
    UserExistsError,
)
from equicast.models import Account, User
from equicast.users import UserStore

__all__ = [
    "Account",
    "AccountExistsError",
    "AccountStore",
    "InvalidCredentialsError",
    "UnknownUserError",
    "User",
    "UserExistsError",
    "UserStore",
    "__version__",
    "default_db_path",
]
