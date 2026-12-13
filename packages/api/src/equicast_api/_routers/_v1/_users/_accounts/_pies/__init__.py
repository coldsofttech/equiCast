"""Pies kept in an account, served under
``/api/v1/users/me/accounts/{account_id}/pies``."""

from fastapi import APIRouter

from equicast_api._routers._v1._users._accounts._pies import _crud, _holdings

router = APIRouter()
router.include_router(_crud._router)
router.include_router(_holdings._router)
