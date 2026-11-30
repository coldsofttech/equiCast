"""Market data, served under ``/api/v1/market``."""

from typing import Annotated

from equicast_market import MarketDataError
from equicast_market.images import fetch_news_image
from fastapi import APIRouter, HTTPException, Query, Response, status

from equicast_api.routers.v1.market import instruments, screener
from equicast_api.routers.v1.market.common import ICON_ERRORS, SEARCH_ERRORS, Market, icon_url
from equicast_api.schemas.v1 import InstrumentResponse

router = APIRouter(prefix="/market", tags=["market"])
router.include_router(instruments.router)
router.include_router(screener.router)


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
    "/news-image",
    summary="Get a news thumbnail",
    responses={
        **ICON_ERRORS,
        status.HTTP_200_OK: {"content": {"image/*": {}}},
    },
    response_class=Response,
)
def get_news_image(
    url: Annotated[str, Query(max_length=2000, description="Thumbnail address from a news article.")],
) -> Response:
    """Return a news thumbnail, fetched here so the app never loads it from another site."""
    try:
        found = fetch_news_image(url)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no image at this address")
    body, kind = found
    return Response(body, media_type=kind, headers={"Cache-Control": "max-age=86400"})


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


@router.delete(
    "/cache",
    summary="Reset the market and Screener data",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def reset_cache(market: Market) -> Response:
    """Delete the market and Screener data kept on this computer; it is downloaded again when next needed."""
    market.clear_cache()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
