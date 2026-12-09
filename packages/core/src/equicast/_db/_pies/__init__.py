"""Reads and writes of the ``pies`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._pies._repository import (
        PieRepository,
    )
    from equicast._db._pies._rows import (
        PieHoldingRow,
        PieRow,
        _holding_row,
        _row,
    )

__all__ = [
    "PieHoldingRow",
    "PieRepository",
    "PieRow",
    "_holding_row",
    "_row",
]

# Where each name lives.
_EXPORTS = {
    "PieRepository": "equicast._db._pies._repository",
    "PieHoldingRow": "equicast._db._pies._rows",
    "PieRow": "equicast._db._pies._rows",
    "_holding_row": "equicast._db._pies._rows",
    "_row": "equicast._db._pies._rows",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
