"""The market data settings."""

import typing as _typing
from importlib import import_module as _import_module

if _typing.TYPE_CHECKING:
    from equicast_market.config._settings import CacheTtls

__all__ = ["CacheTtls"]


def __getattr__(name: str) -> _typing.Any:
    if name in __all__:
        return getattr(_import_module("equicast_market.config._settings"), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
