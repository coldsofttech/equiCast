"""Reads and writes of single trades, kept in step with the holdings they add up to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._transactions._repository import (
        TransactionRepository,
    )
    from equicast._db._transactions._rows import (
        _Change,
        _cost,
        _opening_date,
        _TradeOriginal,
        _TradeRow,
    )

__all__ = [
    "TransactionRepository",
    "_Change",
    "_TradeOriginal",
    "_TradeRow",
    "_cost",
    "_opening_date",
]

# Where each name lives.
_EXPORTS = {
    "TransactionRepository": "equicast._db._transactions._repository",
    "_Change": "equicast._db._transactions._rows",
    "_TradeOriginal": "equicast._db._transactions._rows",
    "_TradeRow": "equicast._db._transactions._rows",
    "_cost": "equicast._db._transactions._rows",
    "_opening_date": "equicast._db._transactions._rows",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
