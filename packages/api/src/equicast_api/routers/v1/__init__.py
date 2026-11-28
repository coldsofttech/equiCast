"""Version 1 of the API, served under ``/api/v1``."""

from fastapi import APIRouter

from equicast_api.routers.v1 import accounts, auth, whoami

router = APIRouter(tags=["v1"])
router.include_router(auth.router)
router.include_router(accounts.router)
router.include_router(whoami.router)

__all__ = ["router"]
