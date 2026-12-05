"""The Screener's local data and the job that keeps it up to date."""

__version__ = "0.1.0"

from typing import TYPE_CHECKING, Any

from equicast_screener import logs as _logs  # noqa: F401  (attaches the NullHandler)

if TYPE_CHECKING:
    from equicast_screener.errors import (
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
    from equicast_screener.models import (
        Listing,
        Scope,
        ScopeImpact,
        ScopeOptions,
        ScopeRule,
        ScreenerPage,
        ScreenerRow,
        ScreenFilter,
        SyncStatus,
    )
    from equicast_screener.store import ScreenerStore
    from equicast_screener.sync import ScreenerSync

__all__ = [
    "InvalidPageError",
    "InvalidRangeError",
    "InvalidRefreshModeError",
    "InvalidScopeError",
    "InvalidSortError",
    "InvalidThreadsError",
    "InvalidTypeError",
    "Listing",
    "Scope",
    "ScopeImpact",
    "ScopeOptions",
    "ScopeRule",
    "ScreenFilter",
    "ScreenerDatabaseError",
    "ScreenerError",
    "ScreenerInputError",
    "ScreenerPage",
    "ScreenerRow",
    "ScreenerStore",
    "ScreenerSync",
    "SyncStatus",
]

# Where each public name lives; it is imported when first asked for.
_EXPORTS = {
    "InvalidPageError": "errors",
    "InvalidRangeError": "errors",
    "InvalidRefreshModeError": "errors",
    "InvalidScopeError": "errors",
    "InvalidSortError": "errors",
    "InvalidThreadsError": "errors",
    "InvalidTypeError": "errors",
    "ScreenerDatabaseError": "errors",
    "ScreenerError": "errors",
    "ScreenerInputError": "errors",
    "Listing": "models",
    "Scope": "models",
    "ScopeImpact": "models",
    "ScopeOptions": "models",
    "ScopeRule": "models",
    "ScreenerPage": "models",
    "ScreenerRow": "models",
    "ScreenFilter": "models",
    "SyncStatus": "models",
    "ScreenerStore": "store",
    "ScreenerSync": "sync",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    value = getattr(import_module(f"{__name__}.{module}"), name)
    globals()[name] = value
    return value
