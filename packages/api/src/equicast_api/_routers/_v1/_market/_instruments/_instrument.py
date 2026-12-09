"""Instrument details and company profile."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market, icon_url
from equicast_api._schemas._v1 import InstrumentDetailsResponse, ProfileResponse

router = APIRouter()


@router.get(
    "/{symbol}",
    summary="Get an instrument",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No instrument with this symbol."},
        **SEARCH_ERRORS,
    },
)
def get_instrument(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> InstrumentDetailsResponse:
    """Return the details of one instrument, such as its exchange, ISIN and tax domicile."""
    from equicast.errors import MarketDataError

    try:
        found = market.details(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no instrument with this symbol")
    return InstrumentDetailsResponse(
        symbol=found.symbol,
        name=found.name,
        exchange=found.exchange,
        quote_type=found.quote_type,
        isin=found.isin,
        tax_domicile=found.tax_domicile,
        website=found.website,
        icon_url=icon_url(found.website),
    )


@router.get(
    "/{symbol}/profile",
    summary="Get a company profile",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No instrument with this symbol."},
        **SEARCH_ERRORS,
    },
)
def get_instrument_profile(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> ProfileResponse:
    """Return what the vendor says about the company: description, sector, address, CEO."""
    from equicast.errors import MarketDataError

    from equicast_api._schemas._v1 import OfficerResponse

    try:
        found = market.profile(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no instrument with this symbol")
    return ProfileResponse(
        description=found.description,
        sector=found.sector,
        industry=found.industry,
        website=found.website,
        address=found.address,
        country=found.country,
        region=found.region,
        employees=found.employees,
        first_trade_date=found.first_trade_date,
        ceos=[OfficerResponse(name=ceo.name, role=ceo.role) for ceo in found.ceos],
    )
