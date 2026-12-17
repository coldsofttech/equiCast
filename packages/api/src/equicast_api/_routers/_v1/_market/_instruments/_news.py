"""Recent news."""

from typing import Annotated

from fastapi import APIRouter, Query

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._routers._v1._market._market_errors import market_errors
from equicast_api._routers._v1._market._params import Symbol
from equicast_api._schemas._v1 import NewsResponse

router = APIRouter()


@router.get(
    "/{symbol}/news",
    summary="Get an instrument's recent news",
    responses=SEARCH_ERRORS,
)
def get_instrument_news(
    market: Market,
    symbol: Symbol,
    days: Annotated[int, Query(ge=1, le=365, description="How many days back to look.")] = 30,
) -> NewsResponse:
    """Return the vendor's news from the last ``days`` days, newest first."""
    from equicast_api._schemas._v1 import NewsArticleResponse

    with market_errors():
        found = market.news(symbol, days)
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
