"""Market data, served under ``/api/v1/market``."""

from functools import lru_cache
from typing import Annotated, Any

from equicast_market import MarketDataError, MarketDataProvider
from equicast_market.icons import domain_of
from equicast_market.cache import CachedProvider
from equicast_market.yfinance import YahooProvider
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from equicast_api.schemas.v1 import InstrumentResponse
from equicast import MarketSearch, default_db_path

router = APIRouter(prefix="/market", tags=["market"])

ICON_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No icon for this website."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid website."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The icon service could not be reached."},
}
SEARCH_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid search."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@lru_cache
def get_market_provider() -> MarketDataProvider:
    """Return the market data vendor, cached on disk in the user's app data folder."""
    return CachedProvider(YahooProvider(), default_db_path().parent / "cache" / "market")


def get_market_search(
    provider: Annotated[MarketDataProvider, Depends(get_market_provider)],
) -> MarketSearch:
    """Return a search over the configured market data vendor."""
    return MarketSearch(provider)


Market = Annotated[MarketSearch, Depends(get_market_search)]


def icon_url(website: str) -> str | None:
    if domain_of(website) is None:
        return None
    return f"/api/v1/market/icon?website={quote(website, safe='')}"


@router.get("/search", summary="Search instruments", responses=SEARCH_ERRORS)
def search_instruments(
    market: Market,
    q: Annotated[str, Query(max_length=50, description="Ticker or name.", examples=["AAPL"])],
) -> list[InstrumentResponse]:
    """Return the instruments matching a ticker or name, best match first."""
    try:
        instruments = market.search(q)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return [
        InstrumentResponse(
            symbol=item.symbol,
            name=item.name,
            exchange=item.exchange,
            instrument_type=item.instrument_type,
            website=item.website,
            icon_url=icon_url(item.website),
        )
        for item in instruments
    ]


@router.get(
    "/icon",
    summary="Get a company icon",
    responses={**ICON_ERRORS, status.HTTP_200_OK: {"content": {"image/png": {}}}},
    response_class=Response,
)
def get_icon(
    market: Market,
    website: Annotated[
        str,
        Query(max_length=253, description="Company website.", examples=["https://www.apple.com"]),
    ],
) -> Response:
    """Return the company's icon image, fetched once and kept on this computer."""
    try:
        image = market.icon(website)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if image is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no icon for this website")
    return Response(image, media_type="image/png", headers={"Cache-Control": "max-age=86400"})
