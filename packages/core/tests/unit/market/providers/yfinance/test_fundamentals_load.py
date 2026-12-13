"""Loading a security's fundamentals."""

from typing import Any

import pytest

from equicast.market import Fundamentals
from equicast.market.providers.yfinance._fundamentals import _load_fundamentals

from .conftest import FakeTickerObject
from .fundamentals_helpers import pd

BASE = {"quoteType": "EQUITY"}


def test_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    _load_fundamentals("SAP.DE")
    assert ticker.symbol == "SAP.DE"


@pytest.mark.parametrize("info", [{}, None, {"quoteType": ""}, {"quoteType": None}, {"a": 1}])
def test_nothing_on_record_gives_none(ticker: FakeTickerObject, info: Any) -> None:
    ticker.info = info
    assert _load_fundamentals("X") is None


def test_only_a_quote_type_gives_empty_figures(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    assert _load_fundamentals("X") == Fundamentals()


def test_every_figure_is_mapped(ticker: FakeTickerObject) -> None:
    ticker.info = {
        **BASE,
        "currency": "USD",
        "regularMarketPrice": 200.0,
        "marketCap": 3e12,
        "trailingEps": 6.0,
        "trailingPE": 33.0,
        "forwardPE": 30.0,
        "trailingPegRatio": 2.0,
        "priceToBook": 40.0,
        "priceToSalesTrailing12Months": 8.0,
        "enterpriseToEbitda": 24.0,
        "forwardEps": 7.0,
        "freeCashflow": 100.0,
        "sharesOutstanding": 4.0,
        "grossMargins": 0.45,
        "operatingMargins": 0.3,
        "profitMargins": 0.25,
        "returnOnEquity": 1.5,
        "returnOnAssets": 0.2,
        "debtToEquity": 150.0,
        "beta": 1.2,
        "dividendRate": 1.0,
        "payoutRatio": 0.15,
        "regularMarketDayLow": 198.0,
        "regularMarketDayHigh": 202.0,
        "fiftyTwoWeekLow": 150.0,
        "fiftyTwoWeekHigh": 220.0,
    }
    result = _load_fundamentals("AAPL")
    assert result == Fundamentals(
        currency="USD",
        price=200.0,
        market_cap=3e12,
        trailing_eps=6.0,
        trailing_pe=33.0,
        forward_pe=30.0,
        peg_ratio=2.0,
        price_to_book=40.0,
        price_to_sales=8.0,
        ev_to_ebitda=24.0,
        forward_eps=7.0,
        free_cash_flow_per_share=25.0,
        gross_margin=0.45,
        operating_margin=0.3,
        profit_margin=0.25,
        return_on_equity=1.5,
        return_on_assets=0.2,
        debt_to_equity=1.5,
        beta=1.2,
        dividend_rate=1.0,
        payout_ratio=0.15,
        dividends_last_year=0,
        day_low=198.0,
        day_high=202.0,
        year_low=150.0,
        year_high=220.0,
    )


@pytest.mark.parametrize(
    ("info", "field", "expected"),
    [
        ({"regularMarketPrice": 5.0, "currentPrice": 9.0}, "price", 5.0),
        ({"currentPrice": 9.0}, "price", 9.0),
        ({"regularMarketPrice": 0, "currentPrice": 9.0}, "price", 9.0),
        ({"trailingPegRatio": 1.0, "pegRatio": 2.0}, "peg_ratio", 1.0),
        ({"pegRatio": 2.0}, "peg_ratio", 2.0),
        ({"regularMarketDayLow": 1.0, "dayLow": 2.0}, "day_low", 1.0),
        ({"dayLow": 2.0}, "day_low", 2.0),
        ({"regularMarketDayHigh": 3.0, "dayHigh": 4.0}, "day_high", 3.0),
        ({"dayHigh": 4.0}, "day_high", 4.0),
    ],
)
def test_primary_keys_win_over_fallbacks(
    ticker: FakeTickerObject, info: dict[str, Any], field: str, expected: float
) -> None:
    ticker.info = {**BASE, **info}
    result = _load_fundamentals("X")
    assert result is not None
    assert getattr(result, field) == expected


def test_debt_to_equity_is_turned_into_a_ratio(ticker: FakeTickerObject) -> None:
    ticker.info = {**BASE, "debtToEquity": 50.0}
    result = _load_fundamentals("X")
    assert result is not None
    assert result.debt_to_equity == 0.5


def test_free_cash_flow_needs_both_figures(ticker: FakeTickerObject) -> None:
    ticker.info = {**BASE, "freeCashflow": 100.0}
    result = _load_fundamentals("X")
    assert result is not None
    assert result.free_cash_flow_per_share is None
    ticker.info = {**BASE, "freeCashflow": 100.0, "sharesOutstanding": 0}
    result = _load_fundamentals("X")
    assert result is not None
    assert result.free_cash_flow_per_share is None


@pytest.mark.parametrize("value", ["12", "n/a", None, True, float("nan"), [1]])
def test_unusable_numbers_become_none(ticker: FakeTickerObject, value: Any) -> None:
    ticker.info = {**BASE, "marketCap": value, "beta": value}
    result = _load_fundamentals("X")
    assert result is not None
    assert result.market_cap is None
    assert result.beta is None


@pytest.mark.parametrize(("currency", "expected"), [("EUR", "EUR"), (None, ""), ("", "")])
def test_currency_is_text(ticker: FakeTickerObject, currency: Any, expected: str) -> None:
    ticker.info = {**BASE, "currency": currency}
    result = _load_fundamentals("X")
    assert result is not None
    assert result.currency == expected


def test_dividends_in_the_last_year_are_counted(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    now = pd.Timestamp.now(tz="UTC")
    index = pd.DatetimeIndex([now - pd.Timedelta(days=d) for d in (30, 120, 500)])
    ticker.dividends = pd.Series([0.1, 0.1, 0.1], index=index)
    result = _load_fundamentals("X")
    assert result is not None
    assert result.dividends_last_year == 2


def test_missing_dividends_count_zero(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    ticker.dividends = None
    result = _load_fundamentals("X")
    assert result is not None
    assert result.dividends_last_year == 0
