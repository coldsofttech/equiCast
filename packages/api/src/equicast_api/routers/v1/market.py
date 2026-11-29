"""Market data, served under ``/api/v1/market``."""

from functools import lru_cache
from typing import Annotated, Any

from equicast_market import MarketDataError
from equicast_market.icons import domain_of, fetch_news_image
from equicast_market.cache import CachedProvider
from equicast_market.yfinance import YahooProvider
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status

from equicast_api.schemas.v1 import (
    CagrResponse,
    HistoryResponse,
    InstrumentDetailsResponse,
    InstrumentResponse,
    NewsArticleResponse,
    NewsResponse,
    OfficerResponse,
    PressureResponse,
    ProfileResponse,
    RangeResponse,
    StatsResponse,
)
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
def get_market_provider() -> CachedProvider:
    """Return the market data vendor, cached on disk in the user's app data folder."""
    return CachedProvider(YahooProvider(), default_db_path().parent / "cache" / "market")


def get_market_search(
    provider: Annotated[CachedProvider, Depends(get_market_provider)],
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
    "/instruments/{symbol}",
    summary="Get an instrument",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No instrument with this symbol."},
        **SEARCH_ERRORS,
    },
)
def get_instrument(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> InstrumentDetailsResponse:
    """Return the details of one instrument, such as its exchange, ISIN and tax domicile."""
    try:
        found = market.details(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no instrument with this symbol")
    return InstrumentDetailsResponse(
        symbol=found.symbol,
        name=found.name,
        exchange=found.exchange,
        quote_type=found.quote_type,
        isin=found.isin,
        tax_domicile=found.tax_domicile,
        website=found.website,
        icon_url=icon_url(found.website),
    )


@router.get(
    "/instruments/{symbol}/cagr",
    summary="Get an instrument's growth",
    responses=SEARCH_ERRORS,
)
def get_instrument_cagr(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> CagrResponse:
    """Return the compound annual growth rate over the last 1, 2, 3, 5 and 10 years."""
    try:
        rates = market.cagr(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return CagrResponse(cagr={str(years): rate for years, rate in rates.items()})


@router.get(
    "/instruments/{symbol}/history",
    summary="Get an instrument's price history",
    responses=SEARCH_ERRORS,
)
def get_instrument_history(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> HistoryResponse:
    """Return every daily open, high, low and close the vendor has, oldest first."""
    try:
        bars = market.history(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return HistoryResponse(
        dates=[bar.day.isoformat() for bar in bars],
        open=[bar.open for bar in bars],
        high=[bar.high for bar in bars],
        low=[bar.low for bar in bars],
        close=[bar.close for bar in bars],
    )


@router.get(
    "/instruments/{symbol}/stats",
    summary="Get an instrument's key figures",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No instrument with this symbol."},
        **SEARCH_ERRORS,
    },
)
def get_instrument_stats(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> StatsResponse:
    """Return market cap, P/E, beta, volatility, dividend figures and the day and 52-week ranges."""
    try:
        found = market.stats(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no instrument with this symbol")
    return StatsResponse(
        currency=found.currency,
        price=found.price,
        market_cap=found.market_cap,
        pe_ratio=found.pe_ratio,
        beta=found.beta,
        volatility=found.volatility,
        dividend_yield=found.dividend_yield,
        dividend_rate=found.dividend_rate,
        dividend_frequency=found.dividend_frequency,
        payout_ratio=found.payout_ratio,
        forward_pe=found.forward_pe,
        peg_ratio=found.peg_ratio,
        price_to_book=found.price_to_book,
        price_to_sales=found.price_to_sales,
        ev_to_ebitda=found.ev_to_ebitda,
        trailing_eps=found.trailing_eps,
        forward_eps=found.forward_eps,
        free_cash_flow_per_share=found.free_cash_flow_per_share,
        gross_margin=found.gross_margin,
        operating_margin=found.operating_margin,
        profit_margin=found.profit_margin,
        return_on_equity=found.return_on_equity,
        return_on_assets=found.return_on_assets,
        debt_to_equity=found.debt_to_equity,
        sharpe_ratio=found.sharpe_ratio,
        max_drawdown=found.max_drawdown,
        day=RangeResponse(low=found.day.low, high=found.day.high) if found.day else None,
        year=RangeResponse(low=found.year.low, high=found.year.high) if found.year else None,
    )


@router.get(
    "/instruments/{symbol}/profile",
    summary="Get a company profile",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No instrument with this symbol."},
        **SEARCH_ERRORS,
    },
)
def get_instrument_profile(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> ProfileResponse:
    """Return what the vendor says about the company: description, sector, address, CEO."""
    try:
        found = market.profile(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no instrument with this symbol")
    return ProfileResponse(
        description=found.description,
        sector=found.sector,
        industry=found.industry,
        website=found.website,
        address=found.address,
        country=found.country,
        region=found.region,
        employees=found.employees,
        first_trade_date=found.first_trade_date,
        ceos=[OfficerResponse(name=ceo.name, role=ceo.role) for ceo in found.ceos],
    )


@router.get(
    "/instruments/{symbol}/pressure",
    summary="Get an instrument's buy and sell pressure",
    responses=SEARCH_ERRORS,
)
def get_instrument_pressure(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> PressureResponse:
    """Return buyers' and sellers' share of volume pressure over the last year.

    A technical proxy for order-flow sentiment, not literal buy and sell order counts.
    """
    try:
        split = market.pressure(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if split is None:
        return PressureResponse(buyers=None, sellers=None)
    return PressureResponse(buyers=split[0], sellers=split[1])


@router.get(
    "/instruments/{symbol}/news",
    summary="Get an instrument's recent news",
    responses=SEARCH_ERRORS,
)
def get_instrument_news(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
    days: Annotated[int, Query(ge=1, le=365, description="How many days back to look.")] = 30,
) -> NewsResponse:
    """Return the vendor's news from the last ``days`` days, newest first."""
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
                summary=article.summary,
                image=article.image,
            )
            for article in found
        ]
    )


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
    summary="Reset the market data cache",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def reset_cache(
    provider: Annotated[CachedProvider, Depends(get_market_provider)],
) -> Response:
    """Delete the market data kept on this computer; it is downloaded again when next needed."""
    provider.clear()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
