"""Reads and writes for importing positions into an account."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._imports._repository import (
        ImportRepository,
    )

__all__ = [
    "ImportRepository",
]

# Where each name lives.
_EXPORTS = {
    "ImportRepository": "equicast._db._imports._repository",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
