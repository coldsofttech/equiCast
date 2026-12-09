"""Every error equiCast raises, including the ones the other packages raise."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast_integrations import ImportParseError
    from equicast_market import MarketDataError, RateLimitError
    from equicast_metrics import MetricsError, MetricsInputError
    from equicast_screener import (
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

    from equicast.errors._accounts import AccountExistsError, UnknownAccountError
    from equicast.errors._base import (
        AlreadyExistsError,
        AuthenticationError,
        DatabaseError,
        EquiCastError,
        NotFoundError,
        ValidationError,
    )
    from equicast.errors._holdings import HoldingExistsError, UnknownHoldingError
    from equicast.errors._imports import (
        DuplicateImportError,
        UnknownImportError,
        UnknownTickerMappingError,
    )
    from equicast.errors._pies import (
        PieExistsError,
        PieHoldingInUseError,
        PieNotEmptyError,
        UnknownPieError,
    )
    from equicast.errors._users import (
        InvalidCredentialsError,
        NotLoggedInError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownUserError,
        UserExistsError,
    )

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
    "InvalidRefreshModeError",
    "InvalidScopeError",
    "InvalidSortError",
    "InvalidThreadsError",
    "InvalidTypeError",
    "MarketDataError",
    "MetricsError",
    "MetricsInputError",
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
    "UnknownHoldingError",
    "UnknownImportError",
    "UnknownPieError",
    "UnknownTickerMappingError",
    "UnknownUserError",
    "UserExistsError",
    "ValidationError",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "AccountExistsError": "equicast.errors._accounts",
    "AlreadyExistsError": "equicast.errors._base",
    "AuthenticationError": "equicast.errors._base",
    "DatabaseError": "equicast.errors._base",
    "DuplicateImportError": "equicast.errors._imports",
    "EquiCastError": "equicast.errors._base",
    "HoldingExistsError": "equicast.errors._holdings",
    "ImportParseError": "equicast_integrations",
    "InvalidCredentialsError": "equicast.errors._users",
    "NotLoggedInError": "equicast.errors._users",
    "InvalidPageError": "equicast_screener",
    "InvalidRangeError": "equicast_screener",
    "InvalidRefreshModeError": "equicast_screener",
    "InvalidScopeError": "equicast_screener",
    "InvalidSortError": "equicast_screener",
    "InvalidThreadsError": "equicast_screener",
    "InvalidTypeError": "equicast_screener",
    "MarketDataError": "equicast_market",
    "MetricsError": "equicast_metrics",
    "MetricsInputError": "equicast_metrics",
    "NotFoundError": "equicast.errors._base",
    "PieExistsError": "equicast.errors._pies",
    "PieHoldingInUseError": "equicast.errors._pies",
    "PieNotEmptyError": "equicast.errors._pies",
    "RateLimitError": "equicast_market",
    "RecoveryNotSetError": "equicast.errors._users",
    "ScreenerDatabaseError": "equicast_screener",
    "ScreenerError": "equicast_screener",
    "ScreenerInputError": "equicast_screener",
    "TooManyAttemptsError": "equicast.errors._users",
    "UnknownAccountError": "equicast.errors._accounts",
    "UnknownHoldingError": "equicast.errors._holdings",
    "UnknownImportError": "equicast.errors._imports",
    "UnknownPieError": "equicast.errors._pies",
    "UnknownTickerMappingError": "equicast.errors._imports",
    "UnknownUserError": "equicast.errors._users",
    "UserExistsError": "equicast.errors._users",
    "ValidationError": "equicast.errors._base",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
