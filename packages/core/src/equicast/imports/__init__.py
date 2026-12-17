"""Importing positions and trades from a broker or spreadsheet file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.imports._positions_plan import cost_price, split_currency
    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.imports._types import (
        MAX_FILE_BYTES,
        MAX_ROWS,
        OPENING_DATE,
        ImportPreview,
        ImportResult,
        LedgerEntry,
        PlannedPosition,
        TradePlan,
    )
    from equicast.integrations import (
        PROVIDERS,
        AveragePriceRow,
        CorporateAction,
        ImportParseError,
        ImportProvider,
        InvalidRow,
        ParseResult,
        TradeRow,
        detect_provider,
        parse_average_price_csv,
        parse_trades_csv,
        parse_trading212,
    )

__all__ = [
    "MAX_FILE_BYTES",
    "MAX_ROWS",
    "OPENING_DATE",
    "PROVIDERS",
    "AveragePriceRow",
    "CorporateAction",
    "ImportInstrument",
    "ImportParseError",
    "ImportPreview",
    "ImportProvider",
    "ImportResult",
    "InvalidRow",
    "LedgerEntry",
    "ParseResult",
    "PlannedPosition",
    "TradePlan",
    "TradeRow",
    "cost_price",
    "detect_provider",
    "parse_average_price_csv",
    "parse_trades_csv",
    "parse_trading212",
    "split_currency",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "AveragePriceRow": "equicast.integrations",
    "CorporateAction": "equicast.integrations",
    "ImportInstrument": "equicast.imports._ticker_mapping",
    "ImportParseError": "equicast.integrations",
    "ImportPreview": "equicast.imports._types",
    "ImportProvider": "equicast.integrations",
    "ImportResult": "equicast.imports._types",
    "InvalidRow": "equicast.integrations",
    "LedgerEntry": "equicast.imports._types",
    "MAX_FILE_BYTES": "equicast.imports._types",
    "MAX_ROWS": "equicast.imports._types",
    "OPENING_DATE": "equicast.imports._types",
    "PROVIDERS": "equicast.integrations",
    "ParseResult": "equicast.integrations",
    "PlannedPosition": "equicast.imports._types",
    "TradePlan": "equicast.imports._types",
    "TradeRow": "equicast.integrations",
    "cost_price": "equicast.imports._positions_plan",
    "detect_provider": "equicast.integrations",
    "parse_average_price_csv": "equicast.integrations",
    "parse_trades_csv": "equicast.integrations",
    "parse_trading212": "equicast.integrations",
    "split_currency": "equicast.imports._positions_plan",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
