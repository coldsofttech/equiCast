"""Searching market data for instruments, whichever vendor supplies it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market._search._search import (
        MarketSearch,
    )

__all__ = [
    "MarketSearch",
]

# Where each name lives.
_EXPORTS = {
    "MarketSearch": "equicast.market._search._search",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
