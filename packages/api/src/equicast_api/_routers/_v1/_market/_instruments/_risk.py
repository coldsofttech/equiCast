"""The risk level of one instrument."""

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._routers._v1._market._market_errors import market_errors
from equicast_api._routers._v1._market._params import Symbol
from equicast_api._schemas._v1 import RiskResponse

router = APIRouter()


@router.get(
    "/{symbol}/risk",
    summary="Get an instrument's risk level",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No instrument with this symbol."},
        **SEARCH_ERRORS,
    },
)
def get_instrument_risk(
    market: Market,
    symbol: Symbol,
) -> RiskResponse:
    """Return the risk level, from 1 to 7, with the figures behind it.

    It is worked out from past weekly prices in the instrument's own currency and limited to the
    range allowed for its kind. An instrument that cannot be rated answers with a null `level`,
    and `reason` says why. Guidance only, not advice.
    """
    from equicast_api._routers._v1._risk_rating import _risk_with_beta

    with market_errors():
        details = market.details(symbol)
        if details is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no instrument with this symbol")
        return _risk_with_beta(market, details)
