"""Models for version 1 of the API."""

from equicast_api.schemas.v1.accounts import AccountCreate, AccountResponse
from equicast_api.schemas.v1.auth import (
    AccountDelete,
    AuthStatusResponse,
    Credentials,
    ProfileUpdate,
    SettingsUpdate,
    UserResponse,
)
from equicast_api.schemas.v1.whoami import WhoAmIResponse

__all__ = [
    "AccountCreate",
    "AccountResponse",
    "AccountDelete",
    "AuthStatusResponse",
    "Credentials",
    "ProfileUpdate",
    "SettingsUpdate",
    "UserResponse",
    "WhoAmIResponse",
]
