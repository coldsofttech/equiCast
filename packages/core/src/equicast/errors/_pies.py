"""Errors about pies."""

from __future__ import annotations

from equicast.errors._base import AlreadyExistsError, EquiCastError, NotFoundError


class PieExistsError(AlreadyExistsError):
    """Raised when the account already has a pie with this name."""


class UnknownPieError(NotFoundError):
    """Raised when the account has no pie with this id."""


class PieHoldingInUseError(EquiCastError):
    """Raised when a holding that still has a quantity would be removed from its pie."""


class PieNotEmptyError(EquiCastError):
    """Raised when a pie that still holds a quantity would be deleted."""
