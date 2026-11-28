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
from equicast_api.schemas.v1.holdings import HoldingCreate, HoldingResponse
from equicast_api.schemas.v1.market import InstrumentResponse
from equicast_api.schemas.v1.whoami import WhoAmIResponse

__all__ = [
    "InstrumentResponse",
    "HoldingCreate",
    "HoldingResponse",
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
