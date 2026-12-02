"""User accounts kept in a local SQLite database. It never prints or exits."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.users.mapping import user_from_row
    from equicast.users.store import UserStore

__all__ = ["UserStore", "user_from_row"]

_LAZY = {
    "UserStore": "equicast.users.store",
    "user_from_row": "equicast.users.mapping",
}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value
