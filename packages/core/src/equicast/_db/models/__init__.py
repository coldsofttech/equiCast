"""The tables, declared once; Alembic migrations are written against these."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db.models._account import AccountTable
    from equicast._db.models._app_setting import AppSettingTable
    from equicast._db.models._base import Base
    from equicast._db.models._goal import GoalTable
    from equicast._db.models._goal_source import GoalSourceTable
    from equicast._db.models._holding import HoldingTable
    from equicast._db.models._import_batch import ImportBatchTable
    from equicast._db.models._import_batch_ticker import ImportBatchTickerTable
    from equicast._db.models._import_run import ImportRunHoldingTable, ImportRunTable
    from equicast._db.models._isin_override import IsinOverrideTable
    from equicast._db.models._password_history import PasswordHistoryTable
    from equicast._db.models._pie import PieTable
    from equicast._db.models._pie_holding import PieHoldingTable
    from equicast._db.models._recovery_answer import RecoveryAnswerTable
    from equicast._db.models._scope_rule import ScopeRuleTable
    from equicast._db.models._ticker_mapping import TickerMappingTable
    from equicast._db.models._transaction import TransactionTable
    from equicast._db.models._transaction_edit import TransactionEditTable
    from equicast._db.models._user import UserTable
    from equicast._db.models._watchlist import WatchlistTable
    from equicast._db.models._watchlist_item import WatchlistItemTable

__all__ = [
    "AccountTable",
    "AppSettingTable",
    "Base",
    "GoalSourceTable",
    "GoalTable",
    "HoldingTable",
    "ImportBatchTable",
    "ImportBatchTickerTable",
    "ImportRunHoldingTable",
    "ImportRunTable",
    "IsinOverrideTable",
    "PasswordHistoryTable",
    "PieHoldingTable",
    "PieTable",
    "RecoveryAnswerTable",
    "ScopeRuleTable",
    "TickerMappingTable",
    "TransactionEditTable",
    "TransactionTable",
    "UserTable",
    "WatchlistItemTable",
    "WatchlistTable",
]

# Each public name is imported from its module the first time it is used. A table is added to
# ``Base.metadata`` only once its module is loaded; ``migrations/env.py`` loads them all.
_EXPORTS = {
    "equicast._db.models._account": ("AccountTable",),
    "equicast._db.models._app_setting": ("AppSettingTable",),
    "equicast._db.models._base": ("Base",),
    "equicast._db.models._goal": ("GoalTable",),
    "equicast._db.models._goal_source": ("GoalSourceTable",),
    "equicast._db.models._holding": ("HoldingTable",),
    "equicast._db.models._import_batch": ("ImportBatchTable",),
    "equicast._db.models._import_batch_ticker": ("ImportBatchTickerTable",),
    "equicast._db.models._import_run": ("ImportRunHoldingTable", "ImportRunTable"),
    "equicast._db.models._isin_override": ("IsinOverrideTable",),
    "equicast._db.models._password_history": ("PasswordHistoryTable",),
    "equicast._db.models._pie": ("PieTable",),
    "equicast._db.models._pie_holding": ("PieHoldingTable",),
    "equicast._db.models._recovery_answer": ("RecoveryAnswerTable",),
    "equicast._db.models._scope_rule": ("ScopeRuleTable",),
    "equicast._db.models._ticker_mapping": ("TickerMappingTable",),
    "equicast._db.models._transaction": ("TransactionTable",),
    "equicast._db.models._transaction_edit": ("TransactionEditTable",),
    "equicast._db.models._user": ("UserTable",),
    "equicast._db.models._watchlist": ("WatchlistTable",),
    "equicast._db.models._watchlist_item": ("WatchlistItemTable",),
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
