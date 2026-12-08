"""Market data provider implementations."""

import typing as _typing
from importlib import import_module as _import_module

if _typing.TYPE_CHECKING:
    from equicast_market.providers._enums import Provider
    from equicast_market.providers._factory import create_provider

__all__ = ["Provider", "create_provider"]

_MODULES = {
    "Provider": "equicast_market.providers._enums",
    "create_provider": "equicast_market.providers._factory",
}


def __getattr__(name: str) -> _typing.Any:
    if name in _MODULES:
        return getattr(_import_module(_MODULES[name]), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
