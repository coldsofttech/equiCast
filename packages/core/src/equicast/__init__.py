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
    HoldingExistsError,
    InvalidCredentialsError,
    NotFoundError,
    PieExistsError,
    RecoveryNotSetError,
    TooManyAttemptsError,
    UnknownAccountError,
    UnknownUserError,
    UserExistsError,
    ValidationError,
)
from equicast.holdings import HoldingStore
from equicast.community import (
    CommunityFundFamilies,
    CommunityIndexProviders,
    CommunityTickers,
)
from equicast.isin import IsinSource, IsinStore, ResolvedIsin, report_url
from equicast.market import MarketSearch
from equicast.models import Account, GeneralSettings, Holding, MarketSettings, Pie, User
from equicast.pies import PieStore
from equicast.logs import LOG_LEVELS, setup_logging
from equicast.settings import AppSettingsStore, SettingsStore
from equicast.users import UserStore

__all__ = [
    "GeneralSettings",
    "Holding",
    "HoldingExistsError",
    "HoldingStore",
    "Account",
    "AccountExistsError",
    "AlreadyExistsError",
    "AuthenticationError",
    "DatabaseError",
    "EquiCastError",
    "AccountStore",
    "InvalidCredentialsError",
    "CommunityFundFamilies",
    "CommunityIndexProviders",
    "CommunityTickers",
    "IsinSource",
    "IsinStore",
    "MarketSearch",
    "MarketSettings",
    "NotFoundError",
    "Pie",
    "ResolvedIsin",
    "PieExistsError",
    "PieStore",
    "RecoveryNotSetError",
    "AppSettingsStore",
    "LOG_LEVELS",
    "SettingsStore",
    "setup_logging",
    "TooManyAttemptsError",
    "UnknownAccountError",
    "UnknownUserError",
    "User",
    "UserExistsError",
    "ValidationError",
    "UserStore",
    "__version__",
    "report_url",
    "default_db_path",
]
