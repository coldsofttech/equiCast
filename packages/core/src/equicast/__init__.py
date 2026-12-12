"""Accounts, pies, holdings, imports and market search. It never prints or exits."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

from equicast._exports import _EXPORTS

__version__ = "0.1.0"

if TYPE_CHECKING:
    from equicast._allocation import SectorWeight, Weight, by_group, by_sector, weighted_rates
    from equicast._classes import asset_class, cap_band, cap_bands
    from equicast._client import EquiCast, Session
    from equicast._db import default_db_path
    from equicast._addons import concentration_measures
    from equicast._diversification import (
        Concentration,
        Coverage,
        Diversification,
        Unclassified,
        concentrate,
        diversify,
        industry_weights,
        label_for,
        rounded_percents,
    )
    from equicast._isin import IsinSource, IsinStore, ResolvedIsin, report_url
    from equicast._logs import DEFAULT_LOG_LEVEL, LOG_LEVELS, setup_logging
    from equicast._ticker_mapping import TickerMapper
    from equicast._valuation import Valuation, Valuer, total_of
    from equicast.accounts import AccountHistory
    from equicast.community import (
        CommunityFundFamilies,
        CommunityIndexProviders,
        CommunityTickers,
    )
    from equicast.errors import (
        AccountExistsError,
        AlreadyExistsError,
        AuthenticationError,
        DatabaseError,
        DuplicateImportError,
        EquiCastError,
        HoldingExistsError,
        InvalidCredentialsError,
        NotFoundError,
        NotLoggedInError,
        PieExistsError,
        PieHoldingInUseError,
        PieNotEmptyError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownAccountError,
        UnknownGoalError,
        UnknownHoldingError,
        UnknownImportError,
        UnknownPieError,
        UnknownTickerMappingError,
        UnknownUserError,
        UnknownWatchlistError,
        UnknownWatchlistItemError,
        UserExistsError,
        ValidationError,
        WatchlistDefaultError,
        WatchlistExistsError,
        WatchlistPinLimitError,
    )
    from equicast.market import MarketSearch
    from equicast.models import (
        Account,
        GeneralSettings,
        Goal,
        GoalContribution,
        GoalProgress,
        GoalSource,
        Holding,
        MarketSettings,
        Pie,
        PieHolding,
        Transaction,
        TransactionPage,
        User,
        Watchlist,
        WatchlistItem,
    )
    from equicast.pies import PieHistory
    from equicast.workspace import Workspace

__all__ = [
    "DEFAULT_LOG_LEVEL",
    "LOG_LEVELS",
    "Account",
    "AccountExistsError",
    "AccountHistory",
    "AlreadyExistsError",
    "AuthenticationError",
    "CommunityFundFamilies",
    "CommunityIndexProviders",
    "CommunityTickers",
    "Concentration",
    "Coverage",
    "DatabaseError",
    "Diversification",
    "DuplicateImportError",
    "EquiCast",
    "EquiCastError",
    "GeneralSettings",
    "Goal",
    "GoalContribution",
    "GoalProgress",
    "GoalSource",
    "Holding",
    "HoldingExistsError",
    "InvalidCredentialsError",
    "IsinSource",
    "IsinStore",
    "MarketSearch",
    "MarketSettings",
    "NotFoundError",
    "NotLoggedInError",
    "Pie",
    "PieExistsError",
    "PieHistory",
    "PieHolding",
    "PieHoldingInUseError",
    "PieNotEmptyError",
    "RecoveryNotSetError",
    "ResolvedIsin",
    "SectorWeight",
    "Session",
    "TickerMapper",
    "TooManyAttemptsError",
    "Transaction",
    "TransactionPage",
    "Unclassified",
    "UnknownAccountError",
    "UnknownGoalError",
    "UnknownHoldingError",
    "UnknownImportError",
    "UnknownPieError",
    "UnknownTickerMappingError",
    "UnknownUserError",
    "UnknownWatchlistError",
    "UnknownWatchlistItemError",
    "User",
    "UserExistsError",
    "ValidationError",
    "Valuation",
    "Valuer",
    "Watchlist",
    "WatchlistDefaultError",
    "WatchlistExistsError",
    "WatchlistItem",
    "WatchlistPinLimitError",
    "Weight",
    "Workspace",
    "__version__",
    "asset_class",
    "by_group",
    "by_sector",
    "cap_band",
    "cap_bands",
    "concentrate",
    "concentration_measures",
    "default_db_path",
    "diversify",
    "industry_weights",
    "label_for",
    "rounded_percents",
    "report_url",
    "setup_logging",
    "total_of",
    "weighted_rates",
]

_LAZY = {name: module for module, names in _EXPORTS.items() for name in names}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(__all__)
