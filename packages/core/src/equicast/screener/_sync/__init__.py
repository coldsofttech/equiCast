"""Keeps the Screener's local data up to date: on launch when it is due, and on request."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.screener._sync._settings import (
        BATCH_SIZE,
        MAX_MARKET_CAP_USD,
        MAX_OFFSET,
        MAX_PAGE_SIZE,
        REFRESH_MODES,
    )
    from equicast.screener._sync._sync import ScreenerSync

__all__ = [
    "BATCH_SIZE",
    "MAX_MARKET_CAP_USD",
    "MAX_OFFSET",
    "MAX_PAGE_SIZE",
    "REFRESH_MODES",
    "ScreenerSync",
]


def __getattr__(name: str) -> Any:
    if name == "ScreenerSync":
        from equicast.screener._sync._sync import ScreenerSync

        return ScreenerSync
    if name in __all__:
        from equicast.screener._sync import _settings

        return getattr(_settings, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
