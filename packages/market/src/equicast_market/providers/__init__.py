"""Market data provider implementations."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_market.providers._enums import Provider
    from equicast_market.providers._factory import create_provider

__all__ = ["Provider", "create_provider"]

_MODULES = {
    "Provider": "equicast_market.providers._enums",
    "create_provider": "equicast_market.providers._factory",
}


def __getattr__(name: str) -> Any:
    if name in _MODULES:
        return getattr(import_module(_MODULES[name]), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
