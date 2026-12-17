"""The signed-in user's profile, settings and account, served under ``/api/v1/users/me``."""

from fastapi import APIRouter

from equicast_api._routers._v1._users import _account, _profile

router: APIRouter = APIRouter()
router.include_router(_profile.router)
router.include_router(_account.router)
