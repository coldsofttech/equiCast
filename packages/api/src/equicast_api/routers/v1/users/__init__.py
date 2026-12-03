"""User profiles, settings and account deletion, served under ``/api/v1/users``."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_api.routers.v1.users.users import (
        REGISTER_ERRORS,
        UNAUTHORIZED,
        Settings,
        Users,
        picture_data_url,
        router,
        user_response,
    )

__all__ = [
    "REGISTER_ERRORS",
    "UNAUTHORIZED",
    "Settings",
    "Users",
    "picture_data_url",
    "router",
    "user_response",
]


def __getattr__(name: str) -> Any:
    if name in __all__:
        return getattr(import_module("equicast_api.routers.v1.users.users"), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
