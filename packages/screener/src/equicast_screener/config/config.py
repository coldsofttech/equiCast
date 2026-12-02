"""Read the Screener's settings, shipped as ``sync.screener.toml`` beside this module."""

from functools import cache
from pathlib import Path
from typing import Any

CONFIG_FILE = Path(__file__).parent / "sync.screener.toml"


@cache
def settings() -> dict[str, Any]:
    """Return the ``[screener]`` table, read once. Treat the result as read-only."""
    import tomllib

    table: dict[str, Any] = tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))["screener"]
    return table
