"""Models for version 1 of the API."""

from equicast_api.schemas.v1.users.accounts.accounts import AccountCreate, AccountResponse
from equicast_api.schemas.v1.auth import AuthStatusResponse, Credentials
from equicast_api.schemas.v1.users.accounts.holdings import HoldingCreate, HoldingResponse
from equicast_api.schemas.v1.market import InstrumentResponse
from equicast_api.schemas.v1.market.instruments import (
    CagrResponse,
    DividendResponse,
    DividendsResponse,
    EarningsEventResponse,
    EventResponse,
    EventsResponse,
    HistoryResponse,
    InstrumentDetailsResponse,
    IntradayResponse,
    LiveQuoteResponse,
    MarketStatusResponse,
    NewsArticleResponse,
    NewsResponse,
    OfficerResponse,
    PressureResponse,
    ProfileResponse,
    RangeResponse,
    RatingEventResponse,
    SplitEventResponse,
    StatsResponse,
)
from equicast_api.schemas.v1.users.accounts.pies import PieCreate, PieResponse
from equicast_api.schemas.v1.settings import (
    ChoiceResponse,
    CurrencyResponse,
    IncomeTaxBandResponse,
    NewsWindowResponse,
    SettingsOptionsResponse,
)
from equicast_api.schemas.v1.users import (
    AccountDelete,
    PasswordChange,
    ProfileUpdate,
    SettingsUpdate,
    UserResponse,
)
from equicast_api.schemas.v1.whoami import WhoAmIResponse

__all__ = [
    "AccountCreate",
    "AccountDelete",
    "AccountResponse",
    "AuthStatusResponse",
    "CagrResponse",
    "ChoiceResponse",
    "Credentials",
    "CurrencyResponse",
    "DividendResponse",
    "DividendsResponse",
    "EarningsEventResponse",
    "EventResponse",
    "EventsResponse",
    "HistoryResponse",
    "HoldingCreate",
    "HoldingResponse",
    "IncomeTaxBandResponse",
    "InstrumentDetailsResponse",
    "InstrumentResponse",
    "IntradayResponse",
    "LiveQuoteResponse",
    "MarketStatusResponse",
    "NewsArticleResponse",
    "NewsResponse",
    "NewsWindowResponse",
    "OfficerResponse",
    "PasswordChange",
    "PieCreate",
    "PieResponse",
    "PressureResponse",
    "ProfileResponse",
    "ProfileUpdate",
    "RangeResponse",
    "RatingEventResponse",
    "SettingsOptionsResponse",
    "SettingsUpdate",
    "SplitEventResponse",
    "StatsResponse",
    "UserResponse",
    "WhoAmIResponse",
]
