"""Password handling."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast._security._passwords import (
        MIN_PASSWORD_LENGTH,
        check_password,
        hash_password,
        new_salt,
        verify_password,
    )
    from equicast._security._recovery import (
        QUESTION_SETS,
        check_choices,
        hash_answer,
        verify_answer,
    )

__all__ = [
    "MIN_PASSWORD_LENGTH",
    "QUESTION_SETS",
    "check_choices",
    "check_password",
    "hash_answer",
    "hash_password",
    "new_salt",
    "verify_answer",
    "verify_password",
]

# Each public name is imported from its module the first time it is used.
_EXPORTS = {
    "equicast._security._passwords": (
        "MIN_PASSWORD_LENGTH",
        "check_password",
        "hash_password",
        "new_salt",
        "verify_password",
    ),
    "equicast._security._recovery": (
        "QUESTION_SETS",
        "check_choices",
        "hash_answer",
        "verify_answer",
    ),
}
_LAZY = {name: module for module, names in _EXPORTS.items() for name in names}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(__all__)
