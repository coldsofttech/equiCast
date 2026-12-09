"""Sign-in, sign-out, account creation and password recovery, served under ``/api/v1/auth``."""

from fastapi import APIRouter

from equicast_api._routers._v1._auth import _account, _recovery

router = APIRouter(prefix="/auth", tags=["auth"])
router.include_router(_account.router)
router.include_router(_recovery.router)

__all__ = ["router"]
