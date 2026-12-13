"""The preferences of an account."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.models.settings._general import (
        Choice,
        Currency,
        GeneralSettings,
        IncomeTaxBand,
    )
    from equicast.models.settings._market import MarketSettings, NewsWindow

__all__ = ["Choice", "Currency", "GeneralSettings", "IncomeTaxBand", "MarketSettings", "NewsWindow"]

# Each public name is imported from its module the first time it is used.
_EXPORTS = {
    "equicast.models.settings._general": (
        "Choice",
        "Currency",
        "GeneralSettings",
        "IncomeTaxBand",
    ),
    "equicast.models.settings._market": ("MarketSettings", "NewsWindow"),
}
_LAZY = {name: module for module, names in _EXPORTS.items() for name in names}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(__all__)
