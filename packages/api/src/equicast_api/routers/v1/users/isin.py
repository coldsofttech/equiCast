"""ISINs, served under ``/api/v1/users/{user_id}/isin``, and the community list behind them."""

from functools import lru_cache
from typing import Annotated

from equicast import IsinStore
from equicast_market.providers import Provider
from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Response, status

from equicast_api.routers.v1.ids import UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.schemas.v1.users.isin import CommunityRefreshResponse, IsinOverride, IsinResponse

router = APIRouter(tags=["isin"])

Symbol = Annotated[str, Path(max_length=20, description="Ticker.", examples=["VWRL"])]


@lru_cache
def get_isin_store() -> IsinStore:
    """Return the ISIN store, created once per process in the user's app data folder."""
    return IsinStore()


Isins = Annotated[IsinStore, Depends(get_isin_store)]


@router.get(
    "/users/{user_id}/isin/{symbol}",
    summary="Resolve an ISIN",
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid ticker."}},
)
def get_isin(
    user_id: UserId,
    symbol: Symbol,
    isins: Isins,
    market: Market,
    exchange: Annotated[str, Query(max_length=20)] = "",
    name: Annotated[str, Query(max_length=200)] = "",
    instrument_type: Annotated[str, Query(max_length=50)] = "",
    x_market_provider: Annotated[Provider, Header()] = Provider.YAHOO_FINANCE,
) -> IsinResponse:
    """Return the user's own ISIN, else the community's, else the market vendor's.

    When none is known the response carries a link to report it to the community.
    """
    from equicast import ValidationError
    from equicast_market import MarketDataError

    try:
        found = isins.resolve(user_id, symbol, exchange)
        if found is None:
            try:
                details = market.details(symbol)
            except MarketDataError:
                details = None
            found = isins.resolve(user_id, symbol, exchange, details.isin if details else "")
        if found is None:
            return IsinResponse(
                report_url=isins.report_url(
                    symbol, name, exchange, instrument_type, x_market_provider.value
                )
            )
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return IsinResponse(isin=found.isin, source=found.source.value)


@router.put(
    "/users/{user_id}/isin/{symbol}",
    summary="Set your own ISIN",
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid ISIN."}},
)
def set_isin(
    user_id: UserId,
    symbol: Symbol,
    body: IsinOverride,
    isins: Isins,
    x_market_provider: Annotated[Provider, Header()] = Provider.YAHOO_FINANCE,
) -> IsinResponse:
    """Use this ISIN for the ticker on the exchange, ahead of the community's and the vendor's.

    With ``report`` set, the response also links to a prefilled GitHub issue that suggests the ISIN
    to the community, for a maintainer to verify.
    """
    from equicast import ValidationError

    try:
        isin = isins.set_override(user_id, symbol, body.exchange, body.isin)
        report = (
            isins.report_url(
                symbol,
                body.name,
                body.exchange,
                body.instrument_type,
                x_market_provider.value,
                isin,
            )
            if body.report
            else None
        )
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return IsinResponse(isin=isin, source="user", report_url=report)


@router.delete(
    "/users/{user_id}/isin/{symbol}",
    summary="Clear your own ISIN",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={status.HTTP_404_NOT_FOUND: {"description": "You set no ISIN for this ticker."}},
)
def clear_isin(
    user_id: UserId,
    symbol: Symbol,
    isins: Isins,
    exchange: Annotated[str, Query(max_length=20)] = "",
) -> Response:
    """Forget the ISIN you set, so the community's or the vendor's is used again."""
    from equicast import ValidationError

    try:
        cleared = isins.clear_override(user_id, symbol, exchange)
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if not cleared:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no ISIN set for this ticker")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/isin/community/refresh", summary="Refresh the community ISIN list")
def refresh_community(isins: Isins) -> CommunityRefreshResponse:
    """Fetch the community's ISIN list again; a failed fetch keeps the stored list."""
    return CommunityRefreshResponse(updated=isins.refresh_community())
