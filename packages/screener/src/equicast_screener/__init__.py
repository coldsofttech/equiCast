"""The Screener's local data and the job that keeps it up to date."""

__version__ = "0.1.0"

import typing as _typing

from equicast_screener import _logs as _logs

if _typing.TYPE_CHECKING:
    from equicast_screener._errors import (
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
    from equicast_screener._models import (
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
    from equicast_screener._store import ScreenerStore
    from equicast_screener._sync import ScreenerSync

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
    "InvalidPageError": "_errors",
    "InvalidRangeError": "_errors",
    "InvalidRefreshModeError": "_errors",
    "InvalidScopeError": "_errors",
    "InvalidSortError": "_errors",
    "InvalidThreadsError": "_errors",
    "InvalidTypeError": "_errors",
    "ScreenerDatabaseError": "_errors",
    "ScreenerError": "_errors",
    "ScreenerInputError": "_errors",
    "Listing": "_models",
    "Scope": "_models",
    "ScopeImpact": "_models",
    "ScopeOptions": "_models",
    "ScopeRule": "_models",
    "ScreenerPage": "_models",
    "ScreenerRow": "_models",
    "ScreenFilter": "_models",
    "SyncStatus": "_models",
    "ScreenerStore": "_store",
    "ScreenerSync": "_sync",
}


def __getattr__(name: str) -> _typing.Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    value = getattr(import_module(f"{__name__}.{module}"), name)
    globals()[name] = value
    return value
