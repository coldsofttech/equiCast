"""Index comparison: a holding, pie or account against a market index."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._routers._v1._market._instruments._price import get_instrument_history
from equicast_api._schemas._v1 import HistoryResponse
from equicast_api._schemas._v1._benchmark import BenchmarkStatusResponse

router = APIRouter(prefix="/benchmark")


@router.get("", summary="Check whether index comparison is available")
def get_benchmark_status() -> BenchmarkStatusResponse:
    """Return whether the licensed Pro add-on for index comparison is installed."""
    from equicast import benchmark_available

    return BenchmarkStatusResponse(available=benchmark_available())


@router.get(
    "/{symbol}/history",
    summary="Get an index's price history to compare with",
    responses={
        **SEARCH_ERRORS,
        status.HTTP_403_FORBIDDEN: {"description": "Needs the Pro index comparison add-on."},
    },
)
def get_benchmark_history(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Index ticker.", examples=["^GSPC"])],
) -> HistoryResponse:
    """Return an index's daily history, for comparing a holding, pie or account with it."""
    from equicast import benchmark_history

    found = benchmark_history(symbol, lambda ticker: get_instrument_history(market, ticker))
    if found is None:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, detail="needs the Pro index comparison add-on"
        )
    return found
