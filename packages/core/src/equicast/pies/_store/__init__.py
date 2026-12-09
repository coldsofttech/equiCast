"""Pies kept in an investment account."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.pies._store._store import (
        _PieStore,
    )

__all__ = [
    "_PieStore",
]

# Where each name lives.
_EXPORTS = {
    "_PieStore": "equicast.pies._store._store",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
