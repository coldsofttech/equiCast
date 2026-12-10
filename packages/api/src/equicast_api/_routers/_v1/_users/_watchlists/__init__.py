"""A user's watchlists, served under ``/api/v1/users/me/watchlists``."""

from fastapi import APIRouter

from equicast_api._routers._v1._users._watchlists import _builtin, _items, _lists, _quotes

router = APIRouter()
# Before the lists, so that "built-in" is not read as a list's id.
router.include_router(_builtin._router)
router.include_router(_lists._router)
router.include_router(_items._router)
router.include_router(_quotes._router)
