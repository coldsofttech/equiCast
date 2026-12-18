"""Instrument details and company profile."""

from typing import Any

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market, icon_url
from equicast_api._routers._v1._market._market_errors import market_errors
from equicast_api._routers._v1._market._params import Symbol
from equicast_api._schemas._v1 import InstrumentDetailsResponse, ProfileResponse

router = APIRouter()


def details_response(found: Any) -> InstrumentDetailsResponse:
    """Return the response for a found instrument."""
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
    "/{symbol}",
    summary="Get an instrument",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No instrument with this symbol."},
        **SEARCH_ERRORS,
    },
)
def get_instrument(
    market: Market,
    symbol: Symbol,
) -> InstrumentDetailsResponse:
    """Return the details of one instrument, such as its exchange, ISIN and tax domicile."""
    with market_errors():
        found = market.details(symbol)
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
    symbol: Symbol,
) -> ProfileResponse:
    """Return what the vendor says about the company: description, sector, address, CEO."""
    from equicast_api._schemas._v1 import OfficerResponse

    with market_errors():
        found = market.profile(symbol)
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
