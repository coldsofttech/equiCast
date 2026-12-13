"""User accounts kept in a local SQLite database. It never prints or exits."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.users._store._store import (
        _UNKNOWN_SALT,
        _UserStore,
    )

__all__ = [
    "_UNKNOWN_SALT",
    "_UserStore",
]

# Where each name lives.
_EXPORTS = {
    "_UNKNOWN_SALT": "equicast.users._store._store",
    "_UserStore": "equicast.users._store._store",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
