"""The risk level of one instrument."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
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
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> RiskResponse:
    """Return the risk level, from 1 to 7, with the figures behind it.

    It is worked out from past weekly prices in the instrument's own currency and limited to the
    range allowed for its kind. An instrument that cannot be rated answers with a null `level`,
    and `reason` says why. Guidance only, not advice.
    """
    from equicast.errors import MarketDataError

    from equicast_api._routers._v1._risk_rating import _holding_risk

    try:
        details = market.details(symbol)
        if details is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no instrument with this symbol")
        stats = market.stats(symbol)
        return _holding_risk(market, details, stats.beta if stats else None)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
