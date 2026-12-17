"""Reads and writes of the ``accounts`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._accounts._repository import AccountRepository
    from equicast._db._accounts._rows import AccountRow, _row

__all__ = ["AccountRepository", "AccountRow", "_row"]

# Where each name lives.
_EXPORTS = {
    "AccountRepository": "equicast._db._accounts._repository",
    "AccountRow": "equicast._db._accounts._rows",
    "_row": "equicast._db._accounts._rows",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
