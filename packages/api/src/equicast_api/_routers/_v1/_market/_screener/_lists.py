"""The lists to filter the Screener by, served under ``/api/v1/market/screener``."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from equicast_api._config import DEFAULT_TYPE, FUND_TYPE, InstrumentType
from equicast_api._routers._v1._market._common import Store
from equicast_api._schemas._v1 import ExchangeResponse, GroupResponse

router = APIRouter()


@router.get("/screener/exchanges", summary="List the exchanges of a type")
def list_screener_exchanges(
    store: Store,
    instrument_type: Annotated[
        InstrumentType, Query(alias="type", description="What to screen.")
    ] = DEFAULT_TYPE,
    region: Annotated[str | None, Query(max_length=20, description="Country code.")] = None,
) -> list[ExchangeResponse]:
    """Return the exchanges that have instruments of a type, largest first, to filter by."""
    found = store.exchanges(instrument_type, region.lower() if region else None)
    return [ExchangeResponse(code=code, count=count) for code, count in found]


@router.get("/screener/sectors", summary="List the sectors of stocks")
def list_screener_sectors(store: Store) -> list[GroupResponse]:
    """Return the sectors stocks are in, by name, to filter by."""
    return [GroupResponse(name=name, count=count) for name, count in store.sectors("EQUITY")]


@router.get("/screener/families", summary="List the fund families of a type")
def list_screener_families(
    store: Store,
    instrument_type: Annotated[
        InstrumentType, Query(alias="type", description="What to screen.")
    ] = FUND_TYPE,
) -> list[GroupResponse]:
    """Return the fund families of a type, by name, to filter by."""
    return [
        GroupResponse(name=name, count=count) for name, count in store.families(instrument_type)
    ]


@router.get("/screener/categories", summary="List the fund categories of a type")
def list_screener_categories(
    store: Store,
    instrument_type: Annotated[
        InstrumentType, Query(alias="type", description="What to screen.")
    ] = FUND_TYPE,
) -> list[GroupResponse]:
    """Return the fund categories of a type, by name, to filter by."""
    return [
        GroupResponse(name=name, count=count) for name, count in store.categories(instrument_type)
    ]


@router.get("/screener/industries", summary="List the industries of stocks")
def list_screener_industries(
    store: Store,
    sector: Annotated[str | None, Query(max_length=100, description="Only this sector's.")] = None,
) -> list[GroupResponse]:
    """Return the industries stocks are in, by name, in one sector when given."""
    found = store.industries("EQUITY", sector or None)
    return [GroupResponse(name=name, count=count) for name, count in found]
