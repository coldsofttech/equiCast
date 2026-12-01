"""The Screener, served under ``/api/v1/market/screener``."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from equicast.community.tickers import request_url
from equicast_screener import ScreenerInputError, ScreenerRow, ScreenFilter
from fastapi import APIRouter, HTTPException, Query, Response, status

from equicast_api.routers.v1.market.common import SEARCH_ERRORS, Store, Sync, icon_url
from equicast_api.schemas.v1 import (
    ExchangeResponse,
    GroupResponse,
    RefreshModeRequest,
    ScreenerResponse,
    ScreenerRowResponse,
    ScreenerStatusResponse,
    ThreadsRequest,
    TickerRequestResponse,
)

router = APIRouter()


def _row_response(row: ScreenerRow) -> ScreenerRowResponse:
    fields = {key: value for key, value in vars(row).items() if key != "website"}
    return ScreenerRowResponse(**fields, icon_url=icon_url(row.website))

InstrumentType = Literal[
    "EQUITY", "ETF", "MUTUALFUND", "INDEX", "CURRENCY", "FUTURE", "CRYPTOCURRENCY"
]


@router.get(
    "/screener",
    summary="Screen instruments",
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: SEARCH_ERRORS[422]},
)
def screen_instruments(
    store: Store,
    instrument_type: Annotated[
        InstrumentType, Query(alias="type", description="What to screen.")
    ] = "EQUITY",
    region: Annotated[
        str | None, Query(max_length=20, description="Country code.", examples=["us"])
    ] = None,
    exchange: Annotated[
        str | None, Query(max_length=20, description="Exchange code.", examples=["NMS"])
    ] = None,
    sector: Annotated[
        str | None, Query(max_length=100, description="Sector.", examples=["Technology"])
    ] = None,
    industry: Annotated[
        str | None, Query(max_length=100, description="Industry.", examples=["Software"])
    ] = None,
    q: Annotated[
        str | None, Query(max_length=50, description="Part of a symbol or name.")
    ] = None,
    include_duplicates: Annotated[
        bool, Query(description="Also list a company on every exchange it is listed on.")
    ] = False,
    market_cap_min: Annotated[
        float | None, Query(ge=0, description="US dollars; the fund size for an ETF or fund.")
    ] = None,
    market_cap_max: Annotated[float | None, Query(ge=0, description="US dollars.")] = None,
    price_min: Annotated[float | None, Query(ge=0)] = None,
    price_max: Annotated[float | None, Query(ge=0)] = None,
    pe_max: Annotated[float | None, Query(gt=0)] = None,
    dividend_yield_min: Annotated[float | None, Query(ge=0, description="Percent.")] = None,
    cagr_min: Annotated[float | None, Query(description="One-year growth, in percent.")] = None,
    change_min: Annotated[float | None, Query(description="Day change, in percent.")] = None,
    change_max: Annotated[float | None, Query(description="Day change, in percent.")] = None,
    sort: Annotated[
        Literal["market_cap", "price", "change", "cagr", "symbol", "name"], Query()
    ] = "market_cap",
    ascending: Annotated[bool, Query()] = False,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
    size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> ScreenerResponse:
    """Return a page of the instruments that meet the filters, from the data kept here."""
    try:
        page = store.query(
            ScreenFilter(
                instrument_type=instrument_type,
                region=region.lower() if region else None,
                exchange=exchange or None,
                sector=sector or None,
                industry=industry or None,
                text=q.strip() if q and q.strip() else None,
                include_duplicates=include_duplicates,
                market_cap_min=market_cap_min,
                market_cap_max=market_cap_max,
                price_min=price_min,
                price_max=price_max,
                pe_max=pe_max,
                dividend_yield_min=dividend_yield_min,
                cagr_min=cagr_min,
                change_min=change_min,
                change_max=change_max,
                sort=sort,
                ascending=ascending,
                offset=offset,
                size=size,
            )
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return ScreenerResponse(
        rows=[_row_response(row) for row in page.rows], total=page.total
    )


@router.get("/screener/exchanges", summary="List the exchanges of a type")
def list_screener_exchanges(
    store: Store,
    instrument_type: Annotated[
        InstrumentType, Query(alias="type", description="What to screen.")
    ] = "EQUITY",
    region: Annotated[str | None, Query(max_length=20, description="Country code.")] = None,
) -> list[ExchangeResponse]:
    """Return the exchanges that have instruments of a type, largest first, to filter by."""
    found = store.exchanges(instrument_type, region.lower() if region else None)
    return [ExchangeResponse(code=code, count=count) for code, count in found]


@router.get("/screener/sectors", summary="List the sectors of stocks")
def list_screener_sectors(store: Store) -> list[GroupResponse]:
    """Return the sectors stocks are in, by name, to filter by."""
    return [GroupResponse(name=name, count=count) for name, count in store.sectors("EQUITY")]


@router.get("/screener/industries", summary="List the industries of stocks")
def list_screener_industries(
    store: Store,
    sector: Annotated[str | None, Query(max_length=100, description="Only this sector's.")] = None,
) -> list[GroupResponse]:
    """Return the industries stocks are in, by name, in one sector when given."""
    found = store.industries("EQUITY", sector or None)
    return [GroupResponse(name=name, count=count) for name, count in found]


@router.get("/screener/status", summary="Get the Screener's refresh status")
def get_screener_status(sync: Sync) -> ScreenerStatusResponse:
    """Return whether the Screener's data is being refreshed, and when it last was."""
    current = sync.status()
    return ScreenerStatusResponse(
        state=current.state,  # type: ignore[arg-type]
        done=current.done,
        total=current.total,
        ready=current.ready,
        last_completed=(
            datetime.fromtimestamp(current.last_completed, UTC) if current.last_completed else None
        ),
        refresh_mode=current.refresh_mode,  # type: ignore[arg-type]
        error=current.error[:200],
        rate_limited=current.rate_limited,
        resume_in=current.resume_in,
        phase=current.phase,  # type: ignore[arg-type]
        threads=current.threads,
        max_threads=current.max_threads,
    )


@router.post(
    "/screener/refresh",
    summary="Refresh the Screener's data now",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    responses={status.HTTP_409_CONFLICT: {"description": "A refresh is already running."}},
)
def refresh_screener(sync: Sync) -> Response:
    """Start refreshing every instrument's figures in the background."""
    if not sync.start(force=True):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="a refresh is already running")
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.put(
    "/screener/refresh-mode",
    summary="Choose when the Screener's data refreshes",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def set_screener_refresh_mode(body: RefreshModeRequest, sync: Sync) -> Response:
    """Refresh daily (once, when the app first starts that day), weekly, or only on request."""
    sync.set_refresh_mode(body.mode)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/screener/threads",
    summary="Choose how many requests the Screener makes at once",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: SEARCH_ERRORS[422]},
)
def set_screener_threads(body: ThreadsRequest, sync: Sync) -> Response:
    """Fetch the Screener's data on this many threads (0 one after another), up to the CPU count."""
    try:
        sync.set_threads(body.threads)
    except ScreenerInputError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
    try:
        return TickerRequestResponse(url=request_url(q, instrument_type or ""))
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
