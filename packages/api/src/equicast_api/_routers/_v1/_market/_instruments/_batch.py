"""Several instruments in one call."""

from typing import Annotated

from fastapi import HTTPException, Query, status

from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._market._instruments._instrument import details_response
from equicast_api._schemas._v1 import InstrumentBatchResponse

_MAX_BATCH = 100


def get_instruments(
    market: Market,
    symbols: Annotated[
        str,
        Query(
            max_length=_MAX_BATCH * 21,
            description=f"Up to {_MAX_BATCH} tickers, separated by commas.",
            examples=["AAPL,MSFT"],
        ),
    ],
) -> InstrumentBatchResponse:
    """Return the details of several instruments in one call, in the order asked.

    A symbol with no match, or that the vendor cannot answer for, is left out, so one bad symbol
    never costs the rest. Use it instead of one call per holding.
    """
    from equicast.errors import MarketDataError

    asked = list(dict.fromkeys(s.strip() for s in symbols.split(",") if s.strip()))
    if len(asked) > _MAX_BATCH or any(len(symbol) > 20 for symbol in asked):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"ask for at most {_MAX_BATCH} symbols of 20 characters",
        )
    found = []
    for symbol in asked:
        try:
            details = market.details(symbol)
        except MarketDataError, ValueError:
            continue
        if details is not None:
            found.append(details_response(details))
    return InstrumentBatchResponse(instruments=found)
