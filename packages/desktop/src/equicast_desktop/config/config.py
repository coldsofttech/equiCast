"""Read the desktop app's settings, shipped as ``app.desktop.toml`` beside this module."""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

CONFIG_FILE = Path(__file__).parent / "app.desktop.toml"


@cache
def settings() -> dict[str, Any]:
    """Return the ``[desktop]`` table, read once. Treat the result as read-only."""
    import tomllib

    table: dict[str, Any] = tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))["desktop"]
    return table
