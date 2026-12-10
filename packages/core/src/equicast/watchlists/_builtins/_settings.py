"""The thresholds and members of the built-in lists, from ``watchlists.core.toml``."""

from __future__ import annotations

from typing import Any

_FILE = "watchlists.core.toml"


def _setting(name: str) -> float:
    from equicast._config import _catalog as catalog

    return float(catalog._section("builtins", _FILE)[name])


def builtin_limit(key: str) -> int | None:
    """Return the most rows a built-in list holds, or None where it is not capped."""
    name = {
        "winners": "movers",
        "losers": "movers",
        "high": "near_rows",
        "low": "near_rows",
        "yield": "yield_rows",
    }.get(key)
    return None if name is None else int(_setting(name))


def market_symbols() -> dict[str, str]:
    """Return the symbols of Global markets in order, each with its instrument type."""
    from equicast._config import _catalog as catalog

    section: dict[str, Any] = catalog._section("markets", _FILE)
    return {symbol: kind for kind, symbols in section.items() for symbol in symbols}
