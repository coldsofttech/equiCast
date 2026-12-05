"""The Screener, served under ``/api/v1/market/screener``."""

from fastapi import APIRouter

from equicast_api.routers.v1.market.screener import query, scope, status, ticker_request

router = APIRouter()
router.include_router(query.router)
router.include_router(scope.router)
router.include_router(status.router)
router.include_router(ticker_request.router)

__all__ = ["router"]
