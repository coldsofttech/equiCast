"""What an ETF or mutual fund holds."""

from typing import Annotated

from fastapi import APIRouter, Path

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._routers._v1._market._market_errors import market_errors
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

    with market_errors():
        found = market.fund_holdings(symbol)
    if found is None:
        return FundHoldingsResponse()
    return FundHoldingsResponse.model_validate(asdict(found))
