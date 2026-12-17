"""Local SQLite storage."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._accounts import AccountRepository, AccountRow
    from equicast._db._database import Database
    from equicast._db._holdings import HoldingRepository, HoldingRow
    from equicast._db._imports import ImportRepository
    from equicast._db._paths import default_db_path, default_log_dir
    from equicast._db._pies import PieHoldingRow, PieRepository, PieRow
    from equicast._db._scope import ScopeRepository, ScopeRow
    from equicast._db._ticker_mappings import TickerMappingRepository, TickerMappingRow
    from equicast._db._transactions import TransactionRepository
    from equicast._db._users import UserRepository, UserRow
    from equicast._db.settings import SettingsRepository
    from equicast._db.settings._app_settings import AppSettingsRepository

__all__ = [
    "AccountRepository",
    "AccountRow",
    "AppSettingsRepository",
    "Database",
    "HoldingRepository",
    "HoldingRow",
    "ImportRepository",
    "PieHoldingRow",
    "PieRepository",
    "PieRow",
    "ScopeRepository",
    "ScopeRow",
    "SettingsRepository",
    "TickerMappingRepository",
    "TickerMappingRow",
    "TransactionRepository",
    "UserRepository",
    "UserRow",
    "default_db_path",
    "default_log_dir",
]

# Each public name is imported from its module the first time it is used.
_EXPORTS = {
    "equicast._db._accounts": ("AccountRepository", "AccountRow"),
    "equicast._db.settings._app_settings": ("AppSettingsRepository",),
    "equicast._db._database": ("Database",),
    "equicast._db._holdings": ("HoldingRepository", "HoldingRow"),
    "equicast._db._imports": ("ImportRepository",),
    "equicast._db._paths": ("default_db_path", "default_log_dir"),
    "equicast._db._pies": ("PieHoldingRow", "PieRepository", "PieRow"),
    "equicast._db._scope": ("ScopeRepository", "ScopeRow"),
    "equicast._db.settings": ("SettingsRepository",),
    "equicast._db._ticker_mappings": ("TickerMappingRepository", "TickerMappingRow"),
    "equicast._db._transactions": ("TransactionRepository",),
    "equicast._db._users": ("UserRepository", "UserRow"),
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
