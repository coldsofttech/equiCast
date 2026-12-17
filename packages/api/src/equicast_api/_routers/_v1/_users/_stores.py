"""Readers that sit on the equiCast database file, one per file, shared by the routes."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING, Any

from equicast_api._sessions import Equi

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


def cached_store(store: Callable[[Path], Any]) -> Callable[[Path], Any]:
    """Return a function that builds ``store`` for a database file once and reuses it."""
    return lru_cache(store)


def store_dependency(at: Callable[[Path], Any]) -> Callable[[Equi], Any]:
    """Return a FastAPI dependency that gives the reader for the equiCast database in use."""

    def _get(equicast: Equi) -> Any:
        return at(equicast.path)

    return _get
