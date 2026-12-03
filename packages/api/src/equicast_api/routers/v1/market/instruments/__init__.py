"""Instruments, served under ``/api/v1/market/instruments``."""

from fastapi import APIRouter

from equicast_api.routers.v1.market.instruments import events, instrument, metrics, news, price

router = APIRouter(prefix="/instruments")
router.include_router(instrument.router)
router.include_router(price.router)
router.include_router(metrics.router)
router.include_router(news.router)
router.include_router(events.router)

__all__ = ["router"]
