"""Read the Screener's settings, shipped as ``screener.toml`` beside the code."""

import tomllib
from functools import cache
from pathlib import Path
from typing import Any

CONFIG_FILE = Path(__file__).parent / "screener.toml"


@cache
def settings() -> dict[str, Any]:
    """Return the ``[screener]`` table, read once. Treat the result as read-only."""
    table: dict[str, Any] = tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))["screener"]
    return table
