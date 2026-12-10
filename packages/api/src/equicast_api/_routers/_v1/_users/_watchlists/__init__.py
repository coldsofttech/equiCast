"""A user's watchlists, served under ``/api/v1/users/me/watchlists``."""

from fastapi import APIRouter

from equicast_api._routers._v1._users._watchlists import _items, _lists, _quotes

router = APIRouter()
router.include_router(_lists._router)
router.include_router(_items._router)
router.include_router(_quotes._router)
