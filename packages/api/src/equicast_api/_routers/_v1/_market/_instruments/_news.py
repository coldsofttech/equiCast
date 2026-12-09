"""Recent news."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._schemas._v1 import NewsResponse

router = APIRouter()


@router.get(
    "/{symbol}/news",
    summary="Get an instrument's recent news",
    responses=SEARCH_ERRORS,
)
def get_instrument_news(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
    days: Annotated[int, Query(ge=1, le=365, description="How many days back to look.")] = 30,
) -> NewsResponse:
    """Return the vendor's news from the last ``days`` days, newest first."""
    from equicast.errors import MarketDataError

    from equicast_api._schemas._v1 import NewsArticleResponse

    try:
        found = market.news(symbol, days)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return NewsResponse(
        articles=[
            NewsArticleResponse(
                title=article.title,
                publisher=article.publisher,
                url=article.url,
                published=article.published,
                summary=article.summary[:2000],
                image=article.image,
            )
            for article in found
        ]
    )
