"""Readers for the files that bring positions and trades into equiCast."""

from __future__ import annotations

__version__ = "0.1.0"

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_integrations._errors import ImportParseError
    from equicast_integrations._generic import parse_average_price_csv, parse_trades_csv
    from equicast_integrations._models import (
        AveragePriceRow,
        CorporateAction,
        InvalidRow,
        ParseResult,
        TradeRow,
    )
    from equicast_integrations._provider import ImportProvider
    from equicast_integrations._registry import PROVIDERS, detect_provider
    from equicast_integrations._trading212 import parse_trading212

# Each public name and the module it lives in, imported on first use.
_EXPORTS = {
    "PROVIDERS": "_registry",
    "detect_provider": "_registry",
    "AveragePriceRow": "_models",
    "CorporateAction": "_models",
    "ImportParseError": "_errors",
    "ImportProvider": "_provider",
    "InvalidRow": "_models",
    "ParseResult": "_models",
    "TradeRow": "_models",
    "parse_average_price_csv": "_generic",
    "parse_trades_csv": "_generic",
    "parse_trading212": "_trading212",
}


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(f"equicast_integrations.{module}"), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(_EXPORTS)


__all__ = [
    "PROVIDERS",
    "AveragePriceRow",
    "CorporateAction",
    "ImportParseError",
    "ImportProvider",
    "InvalidRow",
    "ParseResult",
    "TradeRow",
    "detect_provider",
    "parse_average_price_csv",
    "parse_trades_csv",
    "parse_trading212",
]
