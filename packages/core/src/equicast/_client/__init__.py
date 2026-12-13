"""The public entry point of equiCast: ``EquiCast`` and the ``Session`` it returns."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._client._equicast import EquiCast
    from equicast._client._session import Session

__all__ = ["EquiCast", "Session"]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "EquiCast": "equicast._client._equicast",
    "Session": "equicast._client._session",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
