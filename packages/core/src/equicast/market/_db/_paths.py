"""Where the shared market database lives."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


def _market_db_path() -> Path:
    """Return the file of the market database, in the folder shared by every user."""
    from equicast._config import _catalog as catalog
    from equicast.workspace._workspace import _SHARED_DIR, _cache_root

    layout = catalog._section("workspace", catalog._PATHS)
    path: Path = _cache_root() / _SHARED_DIR / layout["market_db_dir"] / layout["market_db"]
    return path
