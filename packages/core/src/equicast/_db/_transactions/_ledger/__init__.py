"""Helpers that keep a holding in step with its trades, for ``TransactionRepository``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._transactions._ledger._ledger import (
        _EPSILON,
        _TransactionLedger,
    )
    from equicast._db._transactions._ledger._opening import (
        _opening,
    )

__all__ = [
    "_EPSILON",
    "_TransactionLedger",
    "_opening",
]

# Where each name lives.
_EXPORTS = {
    "_EPSILON": "equicast._db._transactions._ledger._ledger",
    "_TransactionLedger": "equicast._db._transactions._ledger._ledger",
    "_opening": "equicast._db._transactions._ledger._opening",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
