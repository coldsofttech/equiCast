"""The desktop app's settings."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_desktop.config.config import settings

__all__ = ["settings"]


def __getattr__(name: str) -> Any:
    if name == "settings":
        from equicast_desktop.config.config import settings

        return settings
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
