"""A user's goals, served under ``/api/v1/users/me/goals``."""

from fastapi import APIRouter

from equicast_api._routers._v1._users._goals import _crud, _status

router = APIRouter()
router.include_router(_crud._router)
router.include_router(_status._router)
