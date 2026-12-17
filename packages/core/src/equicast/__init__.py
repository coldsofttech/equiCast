"""Accounts, pies, holdings, imports and market search. It never prints or exits."""

# ruff: noqa: F405 - the error types come from a star import, for type checkers only

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

from equicast._exports import _EXPORTS

__version__ = "0.1.0"

if TYPE_CHECKING:
    from equicast._addons._benchmark import benchmark_available, benchmark_history
    from equicast._addons._heatmap import heatmap_insights
    from equicast._addons._loader import diversification_insights, use_addons_dir
    from equicast._addons._ui import AddonUi, addon_ui, addon_ui_file
    from equicast._classes import asset_class, cap_band, cap_bands
    from equicast._client import EquiCast, Session
    from equicast._db import default_db_path
    from equicast._license import (
        LicensedFeature,
        LicenseInfo,
        LicenseRequest,
        LicenseType,
        license_status,
        remove_license,
        request_license,
        set_license,
    )
    from equicast._logs import DEFAULT_LOG_LEVEL, LOG_LEVELS, setup_logging
    from equicast.accounts import AccountHistory
    from equicast.community import (
        CommunityFundFamilies,
        CommunityIndexProviders,
        CommunityTickers,
    )
    from equicast.errors import *  # noqa: F403
    from equicast.holdings._allocation import (
        SectorWeight,
        Weight,
        by_group,
        by_sector,
        weighted_rates,
    )
    from equicast.holdings._valuation import QUOTE_BATCH_SIZE, Valuation, Valuer, total_of
    from equicast.imports._ticker_mapping import TickerMapper
    from equicast.market import MarketSearch
    from equicast.market._isin import IsinSource, IsinStore, ResolvedIsin, report_url
    from equicast.metrics._diversification import (
        Concentration,
        Contribution,
        Coverage,
        Diversification,
        Unclassified,
        concentrate,
        diversify,
        label_for,
        rounded_percents,
    )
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
    "QUOTE_BATCH_SIZE",
    "Account",
    "AccountExistsError",
    "AccountHistory",
    "AddonUi",
    "AlreadyExistsError",
    "AuthenticationError",
    "CommunityFundFamilies",
    "CommunityIndexProviders",
    "CommunityTickers",
    "Concentration",
    "Contribution",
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
    "LicenseError",
    "LicenseInfo",
    "LicenseRequest",
    "LicenseType",
    "LicensedFeature",
    "MarketSearch",
    "MarketSettings",
    "NoAddonsError",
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
    "addon_ui",
    "addon_ui_file",
    "asset_class",
    "benchmark_available",
    "benchmark_history",
    "by_group",
    "by_sector",
    "cap_band",
    "cap_bands",
    "concentrate",
    "default_db_path",
    "diversification_insights",
    "diversify",
    "heatmap_insights",
    "label_for",
    "license_status",
    "remove_license",
    "report_url",
    "request_license",
    "rounded_percents",
    "set_license",
    "setup_logging",
    "total_of",
    "use_addons_dir",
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
