"""Key figures, growth and buy and sell pressure."""

from typing import TYPE_CHECKING

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Market
from equicast_api._routers._v1._market._market_errors import market_errors
from equicast_api._routers._v1._market._params import Symbol
from equicast_api._schemas._v1 import CagrResponse, PressureResponse, StatsResponse

if TYPE_CHECKING:
    from equicast import MarketSearch

    from equicast_api._schemas._v1 import RiskResponse

router = APIRouter()


def _risk(market: MarketSearch, symbol: str, beta: float | None) -> RiskResponse | None:
    """Return the risk level, or ``None`` rather than failing the other figures."""
    from equicast.errors import MarketDataError

    from equicast_api._routers._v1._risk_rating import _holding_risk

    try:
        details = market.details(symbol)
        return None if details is None else _holding_risk(market, details, beta)
    except MarketDataError, ValueError:
        return None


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
    symbol: Symbol,
) -> StatsResponse:
    """Return market cap, P/E, beta, volatility, dividends, day/52-week ranges and risk level."""

    from equicast_api._schemas._v1 import RangeResponse

    with market_errors():
        found = market.stats(symbol)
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
        risk=_risk(market, symbol, found.beta),
    )


@router.get(
    "/{symbol}/cagr",
    summary="Get an instrument's growth",
    responses=SEARCH_ERRORS,
)
def get_instrument_cagr(
    symbol: Symbol,
) -> CagrResponse:
    """Return the compound annual growth rate over the last 1, 2, 3, 5 and 10 years.

    Worked out from the prices stored in the market database; nothing is fetched while you wait.
    While the history is not stored yet, `pending` is true and the rates are empty.
    """
    from equicast_api import _market_sync

    rates = _market_sync.stored_cagr(symbol.strip())
    if rates is None:
        return CagrResponse(cagr={}, pending=True)
    return CagrResponse(cagr={str(years): rate for years, rate in rates.items()})


@router.get(
    "/{symbol}/pressure",
    summary="Get an instrument's buy and sell pressure",
    responses=SEARCH_ERRORS,
)
def get_instrument_pressure(
    market: Market,
    symbol: Symbol,
) -> PressureResponse:
    """Return buyers' and sellers' share of volume pressure over the last year.

    A technical proxy for order-flow sentiment, not literal buy and sell order counts.
    """

    with market_errors():
        split = market.pressure(symbol)
    if split is None:
        return PressureResponse(buyers=None, sellers=None)
    return PressureResponse(buyers=split[0], sellers=split[1])
