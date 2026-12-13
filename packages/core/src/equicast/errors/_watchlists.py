"""Errors about watchlists."""

from __future__ import annotations

from equicast.errors._base import AlreadyExistsError, EquiCastError, NotFoundError


class WatchlistExistsError(AlreadyExistsError):
    """Raised when the user already has a watchlist with this name."""


class UnknownWatchlistError(NotFoundError):
    """Raised when the user has no watchlist with this id."""


class UnknownWatchlistItemError(NotFoundError):
    """Raised when the watchlist does not have the symbol."""


class WatchlistPinLimitError(EquiCastError):
    """Raised when pinning another watchlist would pass the limit."""


class WatchlistDefaultError(EquiCastError):
    """Raised when the default watchlist would be deleted."""
