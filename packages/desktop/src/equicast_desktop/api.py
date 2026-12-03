"""The ``equicast_api`` routes as the desktop app mounts them."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import APIRouter


def api_router() -> APIRouter:
    """Return the ``equicast_api`` routes as Cornea mounts them: ``/api/v1/...``.

    Cornea adds the ``/api`` prefix itself and its session gate has already authenticated the
    request, so the standalone API key check is switched off for this process.
    """
    from fastapi import APIRouter

    from equicast_api.config import AuthMode, get_settings
    from equicast_api.routers import v1

    os.environ["EQUICAST_API_AUTH_MODE"] = AuthMode.NONE
    get_settings.cache_clear()
    router = APIRouter(prefix="/v1")
    router.include_router(v1.router)
    return router
