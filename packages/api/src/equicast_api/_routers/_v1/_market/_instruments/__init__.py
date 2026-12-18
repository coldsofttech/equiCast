"""Instruments, served under ``/api/v1/market/instruments``."""

from fastapi import APIRouter

from equicast_api._routers._v1._market._common import SEARCH_ERRORS
from equicast_api._routers._v1._market._instruments import (
    _batch,
    _events,
    _holdings,
    _instrument,
    _metrics,
    _news,
    _price,
    _risk,
)

router = APIRouter(prefix="/instruments")
router.get("", summary="Get several instruments", responses=SEARCH_ERRORS)(_batch.get_instruments)
router.include_router(_instrument.router)
router.include_router(_price.router)
router.include_router(_metrics.router)
router.include_router(_risk.router)
router.include_router(_news.router)
router.include_router(_events.router)
router.include_router(_holdings.router)

__all__ = ["router"]
