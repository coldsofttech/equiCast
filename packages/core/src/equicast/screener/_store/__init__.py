"""The Screener's local data: every known security, with the figures last fetched for it."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.screener._store._store import ScreenerStore

__all__ = ["ScreenerStore"]


def __getattr__(name: str) -> Any:
    if name == "ScreenerStore":
        from equicast.screener._store._store import ScreenerStore

        return ScreenerStore
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
