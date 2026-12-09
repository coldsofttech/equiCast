"""Users: sign-up, sign-in, profiles, passwords and recovery."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._security._passwords import MIN_PASSWORD_LENGTH
    from equicast._security._recovery import QUESTION_SETS

__all__ = [
    "MIN_PASSWORD_LENGTH",
    "QUESTION_SETS",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "MIN_PASSWORD_LENGTH": "equicast._security._passwords",
    "QUESTION_SETS": "equicast._security._recovery",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
