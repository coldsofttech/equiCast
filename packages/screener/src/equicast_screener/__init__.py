"""The Screener's local data and the job that keeps it up to date."""

__version__ = "0.1.0"

import typing as _typing

from equicast_screener import _logs as _logs

if _typing.TYPE_CHECKING:
    from equicast_screener._currencies import MINOR_UNITS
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
    from equicast_screener._listings._catalog import set_extra_listings, valid_listing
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
    from equicast_screener._scope import default_scope
    from equicast_screener._store import ScreenerStore
    from equicast_screener._sync import ScreenerSync
    from equicast_screener._sync._settings import LOOKUPS_PER_SECOND

__all__ = [
    "LOOKUPS_PER_SECOND",
    "MINOR_UNITS",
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
    "default_scope",
    "set_extra_listings",
    "valid_listing",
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
    "MINOR_UNITS": "_currencies",
    "default_scope": "_scope",
    "LOOKUPS_PER_SECOND": "_sync._settings",
    "set_extra_listings": "_listings._catalog",
    "valid_listing": "_listings._catalog",
}


def __getattr__(name: str) -> _typing.Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    value = getattr(import_module(f"{__name__}.{module}"), name)
    globals()[name] = value
    return value
