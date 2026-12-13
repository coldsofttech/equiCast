"""Read the Screener's settings, shipped as ``sync.core.toml`` in core's config."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


def _settings() -> dict[str, Any]:
    """Return the settings, read once. Treat the result as read-only."""
    from equicast._config import _catalog as catalog

    return catalog._read_toml(catalog._SYNC)
