"""The market data settings."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_market.config._settings import CacheTtls

__all__ = ["CacheTtls"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        return getattr(import_module("equicast_market.config._settings"), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
