"""Read the Screener's settings, shipped as ``sync.screener.toml`` beside this module."""

from functools import cache
from pathlib import Path
from typing import Any

_CONFIG_FILE = Path(__file__).parent / "sync.screener.toml"


@cache
def _settings() -> dict[str, Any]:
    """Return the settings, read once. Treat the result as read-only."""
    import tomllib

    table: dict[str, Any] = tomllib.loads(_CONFIG_FILE.read_text(encoding="utf-8"))
    return table
