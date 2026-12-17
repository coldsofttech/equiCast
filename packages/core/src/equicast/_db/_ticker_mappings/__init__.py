"""Reads and writes of the ``ticker_mappings`` and ``isin_overrides`` tables."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._ticker_mappings._isin_overrides import _IsinOverrideRepository
    from equicast._db._ticker_mappings._mappings import _add_mappings
    from equicast._db._ticker_mappings._repository import TickerMappingRepository
    from equicast._db._ticker_mappings._rows import TickerMappingRow, _row

__all__ = [
    "TickerMappingRepository",
    "TickerMappingRow",
    "_IsinOverrideRepository",
    "_add_mappings",
    "_row",
]

# Where each name lives.
_EXPORTS = {
    "TickerMappingRepository": "equicast._db._ticker_mappings._repository",
    "TickerMappingRow": "equicast._db._ticker_mappings._rows",
    "_row": "equicast._db._ticker_mappings._rows",
    "_add_mappings": "equicast._db._ticker_mappings._mappings",
    "_IsinOverrideRepository": "equicast._db._ticker_mappings._isin_overrides",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
