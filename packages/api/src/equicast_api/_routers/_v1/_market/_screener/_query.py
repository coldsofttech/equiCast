"""Screening instruments, served under ``/api/v1/market/screener``."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from equicast_api._config import DEFAULT_SORT, DEFAULT_TYPE, InstrumentType, ScreenerSort
from equicast_api._routers._v1._market._common import SEARCH_ERRORS, CurrentScope, Store
from equicast_api._routers._v1._market._screener._rows import _row_response, _symbol_list
from equicast_api._schemas._v1 import ScreenerResponse

router = APIRouter()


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
    ] = DEFAULT_TYPE,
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
    sort: Annotated[ScreenerSort, Query()] = DEFAULT_SORT,
    ascending: Annotated[bool, Query()] = False,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
    size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> ScreenerResponse:
    """Return a page of the instruments that meet the filters, from the data kept here."""
    from equicast.screener import ScreenFilter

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
