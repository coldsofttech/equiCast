"""Reads and writes of the ``holdings`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._holdings._repository import HoldingRepository
    from equicast._db._holdings._rows import HoldingRow, _row

__all__ = ["HoldingRepository", "HoldingRow", "_row"]

# Where each name lives.
_EXPORTS = {
    "HoldingRepository": "equicast._db._holdings._repository",
    "HoldingRow": "equicast._db._holdings._rows",
    "_row": "equicast._db._holdings._rows",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
