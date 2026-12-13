"""Who is signed in: the bearer-token sessions and the dependencies that read them."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_api._sessions._deps import (
        CurrentSession,
        Equi,
        Registry,
        Token,
        get_equicast,
        get_registry,
    )

_SOURCES = {
    "CurrentSession": "equicast_api._sessions._deps",
    "Equi": "equicast_api._sessions._deps",
    "Registry": "equicast_api._sessions._deps",
    "Token": "equicast_api._sessions._deps",
    "get_equicast": "equicast_api._sessions._deps",
    "get_registry": "equicast_api._sessions._deps",
}

__all__ = ["CurrentSession", "Equi", "Registry", "Token", "get_equicast", "get_registry"]


def __getattr__(name: str) -> Any:
    if name in _SOURCES:
        return getattr(import_module(_SOURCES[name]), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
