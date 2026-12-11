"""What an ETF or mutual fund holds."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._schemas._v1 import FundHoldingsResponse

router = APIRouter()


@router.get(
    "/{symbol}/holdings",
    summary="Get what an ETF or mutual fund holds",
    responses=SEARCH_ERRORS,
)
def get_instrument_holdings(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["VOO"])],
) -> FundHoldingsResponse:
    """Return a fund's top holdings, sector weights and asset allocation.

    All are percentages of the fund. An instrument with no fund data gets an empty answer.
    """
    from dataclasses import asdict

    from equicast.errors import MarketDataError

    try:
        found = market.fund_holdings(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if found is None:
        return FundHoldingsResponse()
    return FundHoldingsResponse.model_validate(asdict(found))
