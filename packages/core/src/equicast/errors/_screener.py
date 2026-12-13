"""The errors the Screener raises."""

from __future__ import annotations

from equicast.errors._base import EquiCastError


class ScreenerError(EquiCastError):
    """Base of every error the Screener raises."""


class ScreenerInputError(ScreenerError, ValueError):
    """Raised when a screen, a page or a setting is not one the Screener offers."""


class InvalidTypeError(ScreenerInputError):
    """Raised when a screen asks for a kind of security the Screener does not offer."""


class InvalidSortError(ScreenerInputError):
    """Raised when a screen sorts on a column the Screener does not offer."""


class InvalidPageError(ScreenerInputError):
    """Raised when a page's size or offset is out of range."""


class InvalidRangeError(ScreenerInputError):
    """Raised when a filter's minimum is above its maximum."""


class InvalidRefreshModeError(ScreenerInputError):
    """Raised when the refresh mode is not one of those the Screener offers."""


class InvalidScopeError(ScreenerInputError):
    """Raised when a scope rule names a field the Screener does not offer, or has no values."""


class InvalidThreadsError(ScreenerInputError):
    """Raised when the number of threads is below 0 or above the number of processors."""


class ScreenerDatabaseError(ScreenerError):
    """Raised when the Screener's data cannot be opened, migrated, read or written."""
