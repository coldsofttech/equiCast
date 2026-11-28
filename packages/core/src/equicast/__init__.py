"""Example package. Rename it to your project's import name."""

__version__ = "0.1.0"

from equicast.db import default_db_path
from equicast.errors import InvalidCredentialsError, UnknownUserError, UserExistsError
from equicast.models import User
from equicast.users import UserStore

__all__ = [
    "InvalidCredentialsError",
    "UnknownUserError",
    "User",
    "UserExistsError",
    "UserStore",
    "__version__",
    "default_db_path",
]
