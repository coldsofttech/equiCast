"""Dividends and key events."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._schemas._v1 import DividendResponse, DividendsResponse, EventsResponse

if TYPE_CHECKING:
    from equicast.market import MarketEvent

    from equicast_api._schemas._v1 import EventResponse

router = APIRouter()


@router.get(
    "/{symbol}/dividends",
    summary="Get an instrument's dividends",
    responses=SEARCH_ERRORS,
)
def get_instrument_dividends(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
    currency: Annotated[
        str,
        Query(
            min_length=3,
            max_length=3,
            description="Currency to value each payment in.",
            examples=["GBP"],
        ),
    ] = "GBP",
) -> DividendsResponse:
    """Return every dividend paid per share, oldest first, valued in ``currency``.

    Each payment is converted at the exchange rate of its own date, not today's.
    """
    from equicast.errors import MarketDataError

    try:
        found = market.dividends(symbol, currency)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return DividendsResponse(payments=[DividendResponse(**vars(payment)) for payment in found])


def _event_response(event: MarketEvent) -> EventResponse:
    from equicast.market import EarningsEvent, RatingEvent

    from equicast_api._schemas._v1 import (
        EarningsEventResponse,
        RatingEventResponse,
        SplitEventResponse,
    )

    if isinstance(event, EarningsEvent):
        return EarningsEventResponse(**vars(event))
    if isinstance(event, RatingEvent):
        return RatingEventResponse(**vars(event))
    return SplitEventResponse(**vars(event))


@router.get(
    "/{symbol}/events",
    summary="Get an instrument's key events",
    responses=SEARCH_ERRORS,
)
def get_instrument_events(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> EventsResponse:
    """Return the earnings reports, analyst rating changes and stock splits, oldest first.

    Earnings the company has yet to report are included, with the date it is expected to.
    """
    from equicast.errors import MarketDataError

    try:
        found = market.events(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return EventsResponse(events=[_event_response(event) for event in found])
