"""User profiles, settings and account deletion, served under ``/api/v1/users/me``."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_api._routers._v1._users._common import (
        REGISTER_ERRORS,
        SIGNED_IN,
        UNAUTHORIZED,
        picture_data_url,
        user_response,
    )
    from equicast_api._routers._v1._users._users import router

_SOURCES = {
    "REGISTER_ERRORS": "equicast_api._routers._v1._users._common",
    "SIGNED_IN": "equicast_api._routers._v1._users._common",
    "UNAUTHORIZED": "equicast_api._routers._v1._users._common",
    "picture_data_url": "equicast_api._routers._v1._users._common",
    "user_response": "equicast_api._routers._v1._users._common",
    "router": "equicast_api._routers._v1._users._users",
}

__all__ = [
    "REGISTER_ERRORS",
    "SIGNED_IN",
    "UNAUTHORIZED",
    "picture_data_url",
    "router",
    "user_response",
]


def __getattr__(name: str) -> Any:
    if name in _SOURCES:
        return getattr(import_module(_SOURCES[name]), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
