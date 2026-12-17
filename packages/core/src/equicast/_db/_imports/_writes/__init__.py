"""The rows one import writes, each added to the caller's open session."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._db._imports._writes._holdings import (
        _save_holdings,
        _save_pie_holdings,
    )
    from equicast._db._imports._writes._records import (
        _pie_prefix,
        _record_batch,
        _record_run,
        _save_ledger,
    )

__all__ = [
    "_pie_prefix",
    "_record_batch",
    "_record_run",
    "_save_holdings",
    "_save_ledger",
    "_save_pie_holdings",
]

# Where each name lives.
_EXPORTS = {
    "_save_holdings": "equicast._db._imports._writes._holdings",
    "_save_pie_holdings": "equicast._db._imports._writes._holdings",
    "_pie_prefix": "equicast._db._imports._writes._records",
    "_record_batch": "equicast._db._imports._writes._records",
    "_record_run": "equicast._db._imports._writes._records",
    "_save_ledger": "equicast._db._imports._writes._records",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
