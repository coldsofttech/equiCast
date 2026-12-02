"""Account and app preferences kept in the local SQLite database."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.settings.app import AppSettingsStore
    from equicast.settings.store import SettingsStore

__all__ = ["AppSettingsStore", "SettingsStore"]

_LAZY = {
    "AppSettingsStore": "equicast.settings.app",
    "SettingsStore": "equicast.settings.store",
}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value
