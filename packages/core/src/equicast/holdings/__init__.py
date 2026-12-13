"""Holdings and their valuation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._valuation import Valuation, Valuer, total_of

__all__ = [
    "Valuation",
    "Valuer",
    "total_of",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "Valuation": "equicast._valuation",
    "Valuer": "equicast._valuation",
    "total_of": "equicast._valuation",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
