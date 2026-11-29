"""Instruments, served under ``/api/v1/market/instruments``."""

from typing import Annotated, Literal

from equicast_market import EarningsEvent, MarketDataError, MarketEvent, RatingEvent
from equicast_market.providers import Provider
from fastapi import APIRouter, Header, HTTPException, Path, Query, status

from equicast_api.routers.v1.market.common import SEARCH_ERRORS, Live, Market, icon_url
from equicast_api.schemas.v1 import (
    CagrResponse,
    DividendResponse,
    DividendsResponse,
    EarningsEventResponse,
    EventResponse,
    EventsResponse,
    HistoryResponse,
    InstrumentDetailsResponse,
    IntradayResponse,
    LiveQuoteResponse,
    MarketStatusResponse,
    NewsArticleResponse,
    NewsResponse,
    OfficerResponse,
    PressureResponse,
    ProfileResponse,
    RangeResponse,
    RatingEventResponse,
    SplitEventResponse,
    StatsResponse,
)

router = APIRouter(prefix="/instruments")


@router.get(
    "/{symbol}",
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
    "/{symbol}/market-status",
    summary="Get whether an instrument's market is open",
    responses=SEARCH_ERRORS,
)
def get_instrument_market_status(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> MarketStatusResponse:
    """Return whether the regular trading session is open now; null if the vendor does not say."""
    try:
        is_open = market.market_open(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return MarketStatusResponse(open=is_open)


@router.get(
    "/{symbol}/live",
    summary="Get an instrument's live price",
    responses=SEARCH_ERRORS,
)
def get_instrument_live_price(
    live: Live,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
    refresh_minutes: Annotated[
        int, Query(ge=1, le=60, description="Minutes between refreshes.")
    ] = 5,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> LiveQuoteResponse:
    """Return the latest price a background thread has stored, and keep refreshing it.

    The first call starts watching the symbol, so the price is null until the first refresh
    lands. The request never waits on the vendor. A symbol nobody asks about for 15 minutes is
    dropped.
    """
    if not symbol.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="symbol must not be empty")
    quote, updated = live.watch(x_market_provider.value, symbol, refresh_minutes)
    if quote is None:
        return LiveQuoteResponse(
            price=None, previous_close=None, change_percent=None, updated=updated
        )
    previous = quote.previous_close
    return LiveQuoteResponse(
        price=quote.price,
        previous_close=previous,
        change_percent=(quote.price / previous - 1) if previous else None,
        currency=quote.currency,
        updated=updated,
    )


@router.get(
    "/{symbol}/cagr",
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
    "/{symbol}/history",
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
    "/{symbol}/intraday",
    summary="Get an instrument's intraday prices",
    responses=SEARCH_ERRORS,
)
def get_instrument_intraday(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> IntradayResponse:
    """Return the last six months of hourly prices, or 60 days of five-minute ones, oldest first."""
    try:
        series = market.intraday(symbol, interval)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return IntradayResponse(
        times=[bar.time.isoformat() for bar in series.bars],
        open=[bar.open for bar in series.bars],
        high=[bar.high for bar in series.bars],
        low=[bar.low for bar in series.bars],
        close=[bar.close for bar in series.bars],
        session_start=series.session_start,
        session_end=series.session_end,
    )


@router.get(
    "/{symbol}/stats",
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
    "/{symbol}/profile",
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
    "/{symbol}/pressure",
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


@router.get(
    "/{symbol}/dividends",
    summary="Get an instrument's dividends",
    responses=SEARCH_ERRORS,
)
def get_instrument_dividends(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
    currency: Annotated[
        str,
        Query(
            min_length=3,
            max_length=3,
            description="Currency to value each payment in.",
            examples=["GBP"],
        ),
    ] = "GBP",
) -> DividendsResponse:
    """Return every dividend paid per share, oldest first, valued in ``currency``.

    Each payment is converted at the exchange rate of its own date, not today's.
    """
    try:
        found = market.dividends(symbol, currency)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return DividendsResponse(payments=[DividendResponse(**vars(payment)) for payment in found])


def _event_response(event: MarketEvent) -> EventResponse:
    if isinstance(event, EarningsEvent):
        return EarningsEventResponse(**vars(event))
    if isinstance(event, RatingEvent):
        return RatingEventResponse(**vars(event))
    return SplitEventResponse(**vars(event))


@router.get(
    "/{symbol}/events",
    summary="Get an instrument's key events",
    responses=SEARCH_ERRORS,
)
def get_instrument_events(
    market: Market,
    symbol: Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])],
) -> EventsResponse:
    """Return the earnings reports, analyst rating changes and stock splits, oldest first.

    Earnings the company has yet to report are included, with the date it is expected to.
    """
    try:
        found = market.events(symbol)
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return EventsResponse(events=[_event_response(event) for event in found])
