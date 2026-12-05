"""Screening and the lists to filter by, served under ``/api/v1/market/screener``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, HTTPException, Query, status

from equicast_api.config import InstrumentType, ScreenerSort
from equicast_api.routers.v1.market.common import SEARCH_ERRORS, CurrentScope, Store
from equicast_api.schemas.v1 import ExchangeResponse, GroupResponse, ScreenerResponse

if TYPE_CHECKING:
    from equicast_screener import ScreenerRow

    from equicast_api.schemas.v1 import ScreenerRowResponse

router = APIRouter()

_DEFAULT_TYPE = InstrumentType("EQUITY")
_FUND_TYPE = InstrumentType("ETF")
_DEFAULT_SORT = ScreenerSort("market_cap")


def _symbol_list(value: str | None) -> tuple[str, ...] | None:
    """The comma-separated symbols as a tuple, or ``None`` when none were given."""
    found = tuple(part.strip() for part in (value or "").split(",") if part.strip())
    return found or None


def _row_response(row: ScreenerRow, in_scope: set[str] | None) -> ScreenerRowResponse:
    from equicast_api.routers.v1.market.common import icon_url
    from equicast_api.schemas.v1 import ScreenerRowResponse

    fields = {key: value for key, value in vars(row).items() if key != "website"}
    return ScreenerRowResponse(
        **fields,
        icon_url=icon_url(row.website),
        in_scope=in_scope is None or row.symbol in in_scope,
    )


@router.get(
    "/screener",
    summary="Screen instruments",
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: SEARCH_ERRORS[422]},
)
def screen_instruments(
    store: Store,
    scope: CurrentScope,
    instrument_type: Annotated[
        InstrumentType, Query(alias="type", description="What to screen.")
    ] = _DEFAULT_TYPE,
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
    q: Annotated[str | None, Query(max_length=50, description="Part of a symbol or name.")] = None,
    symbols: Annotated[
        str | None,
        Query(
            max_length=500,
            description="Only these symbols, separated by commas.",
            examples=["^GSPC,^FTSE"],
        ),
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
    expense_ratio_max: Annotated[
        float | None, Query(ge=0, description="Yearly cost of an ETF or fund, in percent.")
    ] = None,
    beta_max: Annotated[
        float | None,
        Query(description="Beta at most; 5-year for a stock, 3-year for an ETF or fund."),
    ] = None,
    volatility_max: Annotated[
        float | None,
        Query(ge=0, description="Volatility at most, in percent a year over the last year."),
    ] = None,
    base_currency: Annotated[
        str | None,
        Query(
            pattern=r"^[A-Za-z]{3}$",
            description="A currency pair's first currency.",
            examples=["EUR"],
        ),
    ] = None,
    quote_currency: Annotated[
        str | None,
        Query(
            pattern=r"^[A-Za-z]{3}$",
            description="A currency pair's second currency.",
            examples=["USD"],
        ),
    ] = None,
    volume_min: Annotated[
        float | None, Query(ge=0, description="Average daily volume at least.")
    ] = None,
    volume_24h_min: Annotated[
        float | None, Query(ge=0, description="Volume over the last day, at least; crypto only.")
    ] = None,
    circulating_supply_min: Annotated[
        float | None, Query(ge=0, description="Coins in circulation, at least; crypto only.")
    ] = None,
    expires_within_days: Annotated[
        float | None, Query(ge=0, description="A future's contract expires within this many days.")
    ] = None,
    open_interest_min: Annotated[
        float | None, Query(ge=0, description="A future's open contracts, at least.")
    ] = None,
    fund_family: Annotated[
        str | None, Query(max_length=100, description="Only this fund family's.")
    ] = None,
    fund_category: Annotated[
        str | None, Query(max_length=100, description="Only this fund category's.")
    ] = None,
    fund_age_min: Annotated[
        float | None, Query(ge=0, description="Years since an ETF or fund launched.")
    ] = None,
    change_min: Annotated[float | None, Query(description="Day change, in percent.")] = None,
    change_max: Annotated[float | None, Query(description="Day change, in percent.")] = None,
    in_scope: Annotated[
        bool,
        Query(
            description=(
                "List only the securities in the user's scope, so the total, the paging, the "
                "growth filter and the sorts all see just those. Ignored when the scope is "
                "everything, and when no security with figures is in it yet."
            )
        ),
    ] = False,
    sort: Annotated[ScreenerSort, Query()] = _DEFAULT_SORT,
    ascending: Annotated[bool, Query()] = False,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
    size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> ScreenerResponse:
    """Return a page of the instruments that meet the filters, from the data kept here."""
    from equicast_screener import ScreenFilter

    try:
        page = store.query(
            ScreenFilter(
                instrument_type=instrument_type,
                region=region.lower() if region else None,
                exchange=exchange or None,
                sector=sector or None,
                industry=industry or None,
                text=q.strip() if q and q.strip() else None,
                symbols=_symbol_list(symbols),
                include_duplicates=include_duplicates,
                market_cap_min=market_cap_min,
                market_cap_max=market_cap_max,
                price_min=price_min,
                price_max=price_max,
                pe_max=pe_max,
                dividend_yield_min=dividend_yield_min,
                cagr_min=cagr_min,
                expense_ratio_max=expense_ratio_max,
                beta_max=beta_max,
                volatility_max=volatility_max,
                base_currency=base_currency.upper() if base_currency else None,
                quote_currency=quote_currency.upper() if quote_currency else None,
                volume_min=volume_min,
                volume_24h_min=volume_24h_min,
                circulating_supply_min=circulating_supply_min,
                expires_within_days=expires_within_days,
                open_interest_min=open_interest_min,
                fund_family=fund_family or None,
                fund_category=fund_category or None,
                fund_age_min=fund_age_min,
                change_min=change_min,
                change_max=change_max,
                sort=sort,
                ascending=ascending,
                offset=offset,
                size=size,
                scope=scope if in_scope else None,
            )
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    ready = store.scope_symbols(scope, ready_only=True)
    return ScreenerResponse(rows=[_row_response(row, ready) for row in page.rows], total=page.total)


@router.get("/screener/exchanges", summary="List the exchanges of a type")
def list_screener_exchanges(
    store: Store,
    instrument_type: Annotated[
        InstrumentType, Query(alias="type", description="What to screen.")
    ] = _DEFAULT_TYPE,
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
    ] = _FUND_TYPE,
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
    ] = _FUND_TYPE,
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
