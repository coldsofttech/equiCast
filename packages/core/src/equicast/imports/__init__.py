"""Importing positions and trades from a broker or spreadsheet file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._imports._positions_plan import cost_price, split_currency
    from equicast._imports._types import (
        MAX_FILE_BYTES,
        MAX_ROWS,
        OPENING_DATE,
        ImportPreview,
        ImportResult,
        LedgerEntry,
        PlannedPosition,
        TradePlan,
    )
    from equicast._ticker_mapping import ImportInstrument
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
    "ImportInstrument": "equicast._ticker_mapping",
    "ImportParseError": "equicast.integrations",
    "ImportPreview": "equicast._imports._types",
    "ImportProvider": "equicast.integrations",
    "ImportResult": "equicast._imports._types",
    "InvalidRow": "equicast.integrations",
    "LedgerEntry": "equicast._imports._types",
    "MAX_FILE_BYTES": "equicast._imports._types",
    "MAX_ROWS": "equicast._imports._types",
    "OPENING_DATE": "equicast._imports._types",
    "PROVIDERS": "equicast.integrations",
    "ParseResult": "equicast.integrations",
    "PlannedPosition": "equicast._imports._types",
    "TradePlan": "equicast._imports._types",
    "TradeRow": "equicast.integrations",
    "cost_price": "equicast._imports._positions_plan",
    "detect_provider": "equicast.integrations",
    "parse_average_price_csv": "equicast.integrations",
    "parse_trades_csv": "equicast.integrations",
    "parse_trading212": "equicast.integrations",
    "split_currency": "equicast._imports._positions_plan",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
