"""Read the desktop app's settings, shipped as ``app.desktop.toml`` beside this module."""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

_CONFIG_FILE = Path(__file__).parent / "app.desktop.toml"


@cache
def _load_config() -> dict[str, Any]:
    """Return the file's tables, read once. Treat the result as read-only."""
    import tomllib

    table: dict[str, Any] = tomllib.loads(_CONFIG_FILE.read_text(encoding="utf-8"))
    return table
