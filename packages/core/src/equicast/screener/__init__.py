"""The Screener: filter, sort and search securities from locally refreshed data."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast_screener import (
        LOOKUPS_PER_SECOND,
        MINOR_UNITS,
        Listing,
        Scope,
        ScopeImpact,
        ScopeOptions,
        ScopeRule,
        ScreenerPage,
        ScreenerRow,
        ScreenerStore,
        ScreenerSync,
        ScreenFilter,
        SyncStatus,
        default_scope,
        set_extra_listings,
        valid_listing,
    )

__all__ = [
    "LOOKUPS_PER_SECOND",
    "MINOR_UNITS",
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
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "LOOKUPS_PER_SECOND": "equicast_screener",
    "Listing": "equicast_screener",
    "MINOR_UNITS": "equicast_screener",
    "Scope": "equicast_screener",
    "ScopeImpact": "equicast_screener",
    "ScopeOptions": "equicast_screener",
    "ScopeRule": "equicast_screener",
    "ScreenFilter": "equicast_screener",
    "ScreenerPage": "equicast_screener",
    "ScreenerRow": "equicast_screener",
    "ScreenerStore": "equicast_screener",
    "ScreenerSync": "equicast_screener",
    "SyncStatus": "equicast_screener",
    "default_scope": "equicast_screener",
    "set_extra_listings": "equicast_screener",
    "valid_listing": "equicast_screener",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
