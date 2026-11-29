"""Models for version 1 of the API."""

from equicast_api.schemas.v1.accounts import AccountCreate, AccountResponse
from equicast_api.schemas.v1.auth import AuthStatusResponse, Credentials
from equicast_api.schemas.v1.holdings import HoldingCreate, HoldingResponse
from equicast_api.schemas.v1.market import InstrumentResponse
from equicast_api.schemas.v1.market.instruments import (
    CagrResponse,
    HistoryResponse,
    InstrumentDetailsResponse,
    NewsArticleResponse,
    NewsResponse,
    OfficerResponse,
    PressureResponse,
    ProfileResponse,
    RangeResponse,
    StatsResponse,
)
from equicast_api.schemas.v1.pies import PieCreate, PieResponse
from equicast_api.schemas.v1.users import (
    AccountDelete,
    PasswordChange,
    ProfileUpdate,
    SettingsUpdate,
    UserResponse,
)
from equicast_api.schemas.v1.whoami import WhoAmIResponse

__all__ = [
    "CagrResponse",
    "HistoryResponse",
    "InstrumentDetailsResponse",
    "InstrumentResponse",
    "NewsArticleResponse",
    "NewsResponse",
    "OfficerResponse",
    "PressureResponse",
    "ProfileResponse",
    "RangeResponse",
    "StatsResponse",
    "HoldingCreate",
    "HoldingResponse",
    "PieCreate",
    "PieResponse",
    "AccountCreate",
    "AccountResponse",
    "AccountDelete",
    "AuthStatusResponse",
    "Credentials",
    "PasswordChange",
    "ProfileUpdate",
    "SettingsUpdate",
    "UserResponse",
    "WhoAmIResponse",
]
