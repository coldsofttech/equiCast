"""Reads and writes of the ``users`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._users._repository import (
        _PASSWORD_HISTORY,
        UserRepository,
    )
    from equicast._db._users._rows import (
        UserRow,
        _user_row,
    )

__all__ = [
    "_PASSWORD_HISTORY",
    "UserRepository",
    "UserRow",
    "_user_row",
]

# Where each name lives.
_EXPORTS = {
    "_PASSWORD_HISTORY": "equicast._db._users._repository",
    "UserRepository": "equicast._db._users._repository",
    "UserRow": "equicast._db._users._rows",
    "_user_row": "equicast._db._users._rows",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
