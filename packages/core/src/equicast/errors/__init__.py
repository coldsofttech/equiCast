"""Every error equiCast raises, including the ones the other packages raise."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.errors._accounts import AccountExistsError, UnknownAccountError
    from equicast.errors._base import (
        AlreadyExistsError,
        AuthenticationError,
        DatabaseError,
        EquiCastError,
        NotFoundError,
        ValidationError,
    )
    from equicast.errors._goals import UnknownGoalError
    from equicast.errors._holdings import HoldingExistsError, UnknownHoldingError
    from equicast.errors._imports import (
        DuplicateImportError,
        UnknownImportError,
        UnknownTickerMappingError,
    )
    from equicast.errors._license import LicenseError, NoAddonsError
    from equicast.errors._market import (
        InvalidRefreshIntervalError,
        MarketDatabaseError,
        MarketDataError,
        RateLimitError,
    )
    from equicast.errors._metrics import MetricsError, MetricsInputError
    from equicast.errors._pies import (
        PieExistsError,
        PieHoldingInUseError,
        PieNotEmptyError,
        UnknownPieError,
    )
    from equicast.errors._screener import (
        InvalidPageError,
        InvalidRangeError,
        InvalidRefreshModeError,
        InvalidScopeError,
        InvalidSortError,
        InvalidThreadsError,
        InvalidTypeError,
        ScreenerDatabaseError,
        ScreenerError,
        ScreenerInputError,
    )
    from equicast.errors._users import (
        InvalidCredentialsError,
        NotLoggedInError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownUserError,
        UserExistsError,
    )
    from equicast.errors._watchlists import (
        UnknownWatchlistError,
        UnknownWatchlistItemError,
        WatchlistDefaultError,
        WatchlistExistsError,
        WatchlistPinLimitError,
    )
    from equicast.integrations import ImportParseError

__all__ = [
    "AccountExistsError",
    "AlreadyExistsError",
    "AuthenticationError",
    "DatabaseError",
    "DuplicateImportError",
    "EquiCastError",
    "HoldingExistsError",
    "ImportParseError",
    "InvalidCredentialsError",
    "InvalidPageError",
    "InvalidRangeError",
    "InvalidRefreshIntervalError",
    "InvalidRefreshModeError",
    "InvalidScopeError",
    "InvalidSortError",
    "InvalidThreadsError",
    "InvalidTypeError",
    "LicenseError",
    "MarketDataError",
    "MarketDatabaseError",
    "MetricsError",
    "MetricsInputError",
    "NoAddonsError",
    "NotFoundError",
    "NotLoggedInError",
    "PieExistsError",
    "PieHoldingInUseError",
    "PieNotEmptyError",
    "RateLimitError",
    "RecoveryNotSetError",
    "ScreenerDatabaseError",
    "ScreenerError",
    "ScreenerInputError",
    "TooManyAttemptsError",
    "UnknownAccountError",
    "UnknownGoalError",
    "UnknownHoldingError",
    "UnknownImportError",
    "UnknownPieError",
    "UnknownTickerMappingError",
    "UnknownUserError",
    "UnknownWatchlistError",
    "UnknownWatchlistItemError",
    "UserExistsError",
    "ValidationError",
    "WatchlistDefaultError",
    "WatchlistExistsError",
    "WatchlistPinLimitError",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "AccountExistsError": "equicast.errors._accounts",
    "AlreadyExistsError": "equicast.errors._base",
    "AuthenticationError": "equicast.errors._base",
    "DatabaseError": "equicast.errors._base",
    "DuplicateImportError": "equicast.errors._imports",
    "EquiCastError": "equicast.errors._base",
    "HoldingExistsError": "equicast.errors._holdings",
    "ImportParseError": "equicast.integrations",
    "InvalidCredentialsError": "equicast.errors._users",
    "NotLoggedInError": "equicast.errors._users",
    "InvalidPageError": "equicast.errors._screener",
    "InvalidRangeError": "equicast.errors._screener",
    "InvalidRefreshModeError": "equicast.errors._screener",
    "InvalidScopeError": "equicast.errors._screener",
    "InvalidSortError": "equicast.errors._screener",
    "InvalidThreadsError": "equicast.errors._screener",
    "InvalidTypeError": "equicast.errors._screener",
    "LicenseError": "equicast.errors._license",
    "NoAddonsError": "equicast.errors._license",
    "InvalidRefreshIntervalError": "equicast.errors._market",
    "MarketDatabaseError": "equicast.errors._market",
    "MarketDataError": "equicast.errors._market",
    "MetricsError": "equicast.errors._metrics",
    "MetricsInputError": "equicast.errors._metrics",
    "NotFoundError": "equicast.errors._base",
    "PieExistsError": "equicast.errors._pies",
    "PieHoldingInUseError": "equicast.errors._pies",
    "PieNotEmptyError": "equicast.errors._pies",
    "RateLimitError": "equicast.errors._market",
    "RecoveryNotSetError": "equicast.errors._users",
    "ScreenerDatabaseError": "equicast.errors._screener",
    "ScreenerError": "equicast.errors._screener",
    "ScreenerInputError": "equicast.errors._screener",
    "TooManyAttemptsError": "equicast.errors._users",
    "UnknownAccountError": "equicast.errors._accounts",
    "UnknownGoalError": "equicast.errors._goals",
    "UnknownHoldingError": "equicast.errors._holdings",
    "UnknownImportError": "equicast.errors._imports",
    "UnknownPieError": "equicast.errors._pies",
    "UnknownTickerMappingError": "equicast.errors._imports",
    "UnknownUserError": "equicast.errors._users",
    "UserExistsError": "equicast.errors._users",
    "ValidationError": "equicast.errors._base",
    "UnknownWatchlistError": "equicast.errors._watchlists",
    "UnknownWatchlistItemError": "equicast.errors._watchlists",
    "WatchlistDefaultError": "equicast.errors._watchlists",
    "WatchlistExistsError": "equicast.errors._watchlists",
    "WatchlistPinLimitError": "equicast.errors._watchlists",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
