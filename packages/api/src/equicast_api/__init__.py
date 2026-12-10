"""HTTP API for equicast, built with FastAPI."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_api._embedded import embedded_api
    from equicast_api._main import create_app

__version__ = "0.1.0"


def __getattr__(name: str) -> Any:
    if name == "create_app":
        from equicast_api._main import create_app

        return create_app
    if name == "embedded_api":
        from equicast_api._embedded import embedded_api

        return embedded_api
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["__version__", "create_app", "embedded_api"]
