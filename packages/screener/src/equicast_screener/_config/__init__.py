"""The Screener's settings."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_screener._config._config import _settings

__all__ = ["_settings"]


def __getattr__(name: str) -> Any:
    if name == "_settings":
        from equicast_screener._config._config import _settings

        return _settings
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
