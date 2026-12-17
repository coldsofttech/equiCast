"""Dividends and key events."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, Query

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._routers._v1._market._market_errors import market_errors
from equicast_api._routers._v1._market._params import Symbol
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
    symbol: Symbol,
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
    with market_errors():
        found = market.dividends(symbol, currency)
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
    symbol: Symbol,
) -> EventsResponse:
    """Return the earnings reports, analyst rating changes and stock splits, oldest first.

    Earnings the company has yet to report are included, with the date it is expected to.
    """
    with market_errors():
        found = market.events(symbol)
    return EventsResponse(events=[_event_response(event) for event in found])
