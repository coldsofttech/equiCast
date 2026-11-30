"""One listing as the writer takes it: a plain mapping of its fields."""

from __future__ import annotations

from typing import Any

Row = dict[str, str]


def quote_row(quote: dict[str, Any], region: str, kind: str) -> Row | None:
    """Return the row for a Yahoo quote, or ``None`` when it has no symbol or no name."""
    name = (quote.get("longName") or quote.get("shortName") or "").strip()
    symbol = (quote.get("symbol") or "").strip()
    if not name or not symbol:
        return None
    return {
        "symbol": symbol,
        "name": name,
        "type": kind,
        "exchange": quote.get("exchange") or "",
        "region": region,
        "currency": quote.get("currency") or "",
    }
