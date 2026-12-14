"""Importing positions from a file into an account, served under
``/api/v1/users/me/accounts/{account_id}/imports`` (preview) and
``/api/v1/users/me/imports/{import_id}/commit``."""

from fastapi import APIRouter

from equicast_api._routers._v1._users._accounts._imports import _commit, _preview, _progress, _runs

router = APIRouter(prefix="/users/me", tags=["imports"])
router.include_router(_preview._router)
router.include_router(_progress._router)
router.include_router(_commit._router)
router.include_router(_runs._router)
