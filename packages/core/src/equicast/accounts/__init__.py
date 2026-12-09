"""Investment accounts: the store, and an account's value and profit over time."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.accounts._history import AccountHistory

__all__ = [
    "AccountHistory",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "AccountHistory": "equicast.accounts._history",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
