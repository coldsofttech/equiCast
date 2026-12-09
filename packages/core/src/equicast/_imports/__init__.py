"""Importing positions from a file.

The readers live in ``equicast_integrations`` and are pure: they take a file-like object and return
a ``ParseResult``, or raise ``ImportParseError`` when the file itself is the wrong shape. A row that
cannot be used is collected as an ``InvalidRow`` and never stops the rest of the file.
``plan_average_positions`` and ``plan_trades`` turn parsed rows into the positions an import would
write, given what an account already holds, without touching storage.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_integrations import (
        PROVIDERS,
        AveragePriceRow,
        CorporateAction,
        ImportParseError,
        InvalidRow,
        ParseResult,
        TradeRow,
        parse_average_price_csv,
        parse_trades_csv,
        parse_trading212,
    )

    from equicast._imports._positions_plan import (
        _combine,
        _detect_source,
        _plan_average_positions,
        cost_price,
        split_currency,
    )
    from equicast._imports._store import (
        _ImportStore,
    )
    from equicast._imports._trades_plan import (
        _by_destination,
        _isin,
        _key,
        _mapping_source,
        _plan_trades,
        _positions,
        _with_symbols,
    )
    from equicast._imports._types import (
        _AVERAGE_COST_NOTE,
        _EPSILON,
        _MANUAL,
        _MINOR_CURRENCIES,
        _OPENING_KEY,
        _POSITIONS_REFUSED,
        _PRESETS,
        _PREVIEW_SECONDS,
        _QUANTITY_DECIMALS,
        MAX_FILE_BYTES,
        MAX_ROWS,
        OPENING_DATE,
        ImportPreview,
        ImportResult,
        LedgerEntry,
        PlannedPosition,
        TradePlan,
        _Pending,
    )
    from equicast._ticker_mapping import (
        ImportInstrument,
    )

__all__ = [
    "MAX_FILE_BYTES",
    "MAX_ROWS",
    "OPENING_DATE",
    "PROVIDERS",
    "_AVERAGE_COST_NOTE",
    "_EPSILON",
    "_MANUAL",
    "_MINOR_CURRENCIES",
    "_OPENING_KEY",
    "_POSITIONS_REFUSED",
    "_PRESETS",
    "_PREVIEW_SECONDS",
    "_QUANTITY_DECIMALS",
    "AveragePriceRow",
    "CorporateAction",
    "ImportInstrument",
    "ImportParseError",
    "ImportPreview",
    "ImportResult",
    "InvalidRow",
    "LedgerEntry",
    "ParseResult",
    "PlannedPosition",
    "TradePlan",
    "TradeRow",
    "_ImportStore",
    "_Pending",
    "_by_destination",
    "_combine",
    "_detect_source",
    "_isin",
    "_key",
    "_mapping_source",
    "_plan_average_positions",
    "_plan_trades",
    "_positions",
    "_with_symbols",
    "cost_price",
    "parse_average_price_csv",
    "parse_trades_csv",
    "parse_trading212",
    "split_currency",
]

# Where each name lives.
_EXPORTS = {
    "PROVIDERS": "equicast_integrations",
    "AveragePriceRow": "equicast_integrations",
    "CorporateAction": "equicast_integrations",
    "ImportParseError": "equicast_integrations",
    "InvalidRow": "equicast_integrations",
    "ParseResult": "equicast_integrations",
    "TradeRow": "equicast_integrations",
    "parse_average_price_csv": "equicast_integrations",
    "parse_trades_csv": "equicast_integrations",
    "parse_trading212": "equicast_integrations",
    "_combine": "equicast._imports._positions_plan",
    "cost_price": "equicast._imports._positions_plan",
    "_detect_source": "equicast._imports._positions_plan",
    "_plan_average_positions": "equicast._imports._positions_plan",
    "split_currency": "equicast._imports._positions_plan",
    "_ImportStore": "equicast._imports._store",
    "_by_destination": "equicast._imports._trades_plan",
    "_isin": "equicast._imports._trades_plan",
    "_key": "equicast._imports._trades_plan",
    "_mapping_source": "equicast._imports._trades_plan",
    "_positions": "equicast._imports._trades_plan",
    "_with_symbols": "equicast._imports._trades_plan",
    "_plan_trades": "equicast._imports._trades_plan",
    "_EPSILON": "equicast._imports._types",
    "_AVERAGE_COST_NOTE": "equicast._imports._types",
    "_MANUAL": "equicast._imports._types",
    "MAX_FILE_BYTES": "equicast._imports._types",
    "MAX_ROWS": "equicast._imports._types",
    "_MINOR_CURRENCIES": "equicast._imports._types",
    "OPENING_DATE": "equicast._imports._types",
    "_OPENING_KEY": "equicast._imports._types",
    "_POSITIONS_REFUSED": "equicast._imports._types",
    "_PRESETS": "equicast._imports._types",
    "_PREVIEW_SECONDS": "equicast._imports._types",
    "_QUANTITY_DECIMALS": "equicast._imports._types",
    "ImportPreview": "equicast._imports._types",
    "ImportResult": "equicast._imports._types",
    "LedgerEntry": "equicast._imports._types",
    "PlannedPosition": "equicast._imports._types",
    "TradePlan": "equicast._imports._types",
    "_Pending": "equicast._imports._types",
    "ImportInstrument": "equicast._ticker_mapping",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    return getattr(import_module(module), name)
