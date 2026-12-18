"""Market data, served under ``/api/v1/users/me/market``."""

from typing import Annotated

from equicast.errors import MarketDataError
from equicast.market import fetch_news_image
from fastapi import APIRouter, Header, HTTPException, Query, Response, status

from equicast_api import _market_sync
from equicast_api._routers._v1._market import (
    _benchmark,
    _heatmap,
    _instruments,
    _screener,
    _sync,
)
from equicast_api._routers._v1._market._common import (
    ICON_ERRORS,
    SEARCH_ERRORS,
    Market,
    SharedMarket,
    icon_url,
)
from equicast_api._routers._v1._market._icon_reply import icon_reply
from equicast_api._routers._v1._paths import ICON_ROUTE, MARKET_PREFIX
from equicast_api._schemas._v1 import InstrumentResponse

router = APIRouter(prefix=MARKET_PREFIX, tags=["market"])
# Icons and news thumbnails are not a user's data, so they are served outside ``/users/me``.
public_router = APIRouter(prefix=MARKET_PREFIX, tags=["market"])
router.include_router(_instruments.router)
router.include_router(_screener.router)
router.include_router(_sync.router)
router.include_router(_heatmap.router)
router.include_router(_benchmark.router)


@router.get("/search", summary="Search instruments", responses=SEARCH_ERRORS)
def search_instruments(
    market: Market,
    q: Annotated[str, Query(max_length=50, description="Ticker or name.", examples=["AAPL"])],
) -> list[InstrumentResponse]:
    """Return the instruments matching a ticker or name, best match first."""
    try:
        _instruments = market.search(q)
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
        for item in _instruments
    ]


@public_router.get(
    "/news-image",
    summary="Get a news thumbnail",
    responses={
        **ICON_ERRORS,
        status.HTTP_200_OK: {"content": {"image/*": {}}},
    },
    response_class=Response,
)
def get_news_image(
    url: Annotated[
        str, Query(max_length=2000, description="Thumbnail address from a news article.")
    ],
) -> Response:
    """Return a news thumbnail, kept in the market database once it is fetched from its site.

    The app never loads the picture from another site itself.
    """
    found = _market_sync.stored_news_image(url)
    if found is None:
        try:
            found = fetch_news_image(url)
        except MarketDataError as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
        if found is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no image at this address")
        _market_sync.keep_news_image(url, *found)
    body, kind = found
    return Response(body, media_type=kind, headers={"Cache-Control": "max-age=86400"})


@public_router.get(
    ICON_ROUTE,
    summary="Get a company icon",
    responses={
        **ICON_ERRORS,
        status.HTTP_200_OK: {"content": {"image/png": {}}},
        status.HTTP_304_NOT_MODIFIED: {"description": "The caller already has this icon."},
    },
    response_class=Response,
)
def get_icon(
    market: SharedMarket,
    website: Annotated[
        str,
        Query(max_length=253, description="Company website.", examples=["https://www.apple.com"]),
    ],
    if_none_match: Annotated[
        str | None, Header(max_length=200, description="The ETag of the icon the caller has.")
    ] = None,
) -> Response:
    """Return the company's icon, fetched once per domain and kept in the market database.

    The icon is kept for 30 days; a domain with no icon is asked about again after a day.
    """
    try:
        image = market.icon(website)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return icon_reply(image, if_none_match)


@router.delete(
    "/cache",
    summary="Reset the market and Screener data",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def reset_cache(market: Market) -> Response:
    """Delete the market and Screener data kept here; it is downloaded again when needed."""
    market.clear_cache()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
