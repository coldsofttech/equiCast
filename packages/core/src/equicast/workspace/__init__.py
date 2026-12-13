"""A user's data folder: the Screener's store and the market search kept inside it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.workspace._workspace import Workspace

__all__ = ["Workspace"]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "Workspace": "equicast.workspace._workspace",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
