"""The base of every error the library raises, and the generic ones the others build on."""

from __future__ import annotations


class EquiCastError(Exception):
    """Base class of every error raised by equiCast."""


class ValidationError(EquiCastError, ValueError):
    """Raised when a value is empty, too long, unsupported or otherwise invalid."""


class NotFoundError(EquiCastError):
    """Raised when something that was asked for does not exist."""


class AlreadyExistsError(EquiCastError):
    """Raised when something that must be unique already exists."""


class AuthenticationError(EquiCastError):
    """Raised when someone cannot be signed in."""


class DatabaseError(EquiCastError):
    """Raised when the local database cannot be opened or brought up to date."""
