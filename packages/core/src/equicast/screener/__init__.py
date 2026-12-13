"""The Screener: filter, sort and search securities from locally refreshed data."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy
from equicast.screener import _logs as _logs  # attaches the NullHandler

if TYPE_CHECKING:
    from equicast.screener._currencies import MINOR_UNITS
    from equicast.screener._listings._catalog import (
        INSTRUMENT_TYPES,
        set_extra_listings,
        valid_listing,
    )
    from equicast.screener._models import (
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
    from equicast.screener._scope import default_scope, with_tickers
    from equicast.screener._store import ScreenerStore
    from equicast.screener._store._sort_fields import SORT_FIELDS
    from equicast.screener._sync import ScreenerSync
    from equicast.screener._sync._settings import LOOKUPS_PER_SECOND

__all__ = [
    "INSTRUMENT_TYPES",
    "LOOKUPS_PER_SECOND",
    "MINOR_UNITS",
    "SORT_FIELDS",
    "Listing",
    "Scope",
    "ScopeImpact",
    "ScopeOptions",
    "ScopeRule",
    "ScreenFilter",
    "ScreenerPage",
    "ScreenerRow",
    "ScreenerStore",
    "ScreenerSync",
    "SyncStatus",
    "default_scope",
    "set_extra_listings",
    "valid_listing",
    "with_tickers",
]

# Where each public name lives; it is imported when first asked for.
_EXPORTS: dict[str, str | tuple[str, str]] = {
    "Listing": "equicast.screener._models",
    "Scope": "equicast.screener._models",
    "ScopeImpact": "equicast.screener._models",
    "ScopeOptions": "equicast.screener._models",
    "ScopeRule": "equicast.screener._models",
    "ScreenerPage": "equicast.screener._models",
    "ScreenerRow": "equicast.screener._models",
    "ScreenFilter": "equicast.screener._models",
    "SyncStatus": "equicast.screener._models",
    "ScreenerStore": "equicast.screener._store",
    "ScreenerSync": "equicast.screener._sync",
    "MINOR_UNITS": "equicast.screener._currencies",
    "default_scope": "equicast.screener._scope",
    "with_tickers": "equicast.screener._scope",
    "LOOKUPS_PER_SECOND": "equicast.screener._sync._settings",
    "set_extra_listings": "equicast.screener._listings._catalog",
    "valid_listing": "equicast.screener._listings._catalog",
    "SORT_FIELDS": "equicast.screener._store._sort_fields",
    "INSTRUMENT_TYPES": "equicast.screener._listings._catalog",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
