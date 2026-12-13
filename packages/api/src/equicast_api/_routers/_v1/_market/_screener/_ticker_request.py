"""Requesting a ticker the Screener lacks, served under ``/api/v1/market``."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from equicast_api._config import InstrumentType
from equicast_api._routers._v1._market._common import SEARCH_ERRORS
from equicast_api._schemas._v1 import TickerRequestResponse

router = APIRouter()


@router.get(
    "/ticker-request",
    summary="Get the issue for requesting a missing ticker",
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: SEARCH_ERRORS[422]},
)
def get_ticker_request(
    q: Annotated[str, Query(max_length=50, description="The symbol searched for.")],
    instrument_type: Annotated[
        InstrumentType | None, Query(alias="type", description="What was being searched.")
    ] = None,
) -> TickerRequestResponse:
    """Return a prefilled GitHub issue asking for a ticker that could not be found."""
    from equicast.community import ticker_request_url

    try:
        return TickerRequestResponse(url=ticker_request_url(q, instrument_type or ""))
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
