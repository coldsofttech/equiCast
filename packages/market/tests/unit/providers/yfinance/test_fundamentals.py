import sys
import types
from typing import Any

import pytest

from equicast_market import Fundamentals, MarketDataError
from equicast_market.providers.yfinance import fundamentals
from equicast_market.providers.yfinance.fundamentals import (
    _dividends_last_year,
    _ratio,
    load_fundamentals,
)

from .conftest import FakeTickerObject

pd = pytest.importorskip("pandas")

BASE = {"quoteType": "EQUITY"}


class RaisingInfo:
    """A ticker whose ``info`` lookup fails, as when Yahoo cannot be reached."""

    def __init__(self, error: Exception) -> None:
        self.error = error

    @property
    def info(self) -> Any:
        raise self.error


# --- _ratio -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("numerator", "denominator", "expected"),
    [(10.0, 4.0, 2.5), (0.0, 4.0, 0.0), (-8.0, 2.0, -4.0), (1.0, 0.5, 2.0)],
)
def test_ratio_divides(numerator: float, denominator: float, expected: float) -> None:
    assert _ratio(numerator, denominator) == expected


@pytest.mark.parametrize(
    ("numerator", "denominator"), [(None, 2.0), (2.0, None), (2.0, 0.0), (None, None), (None, 0.0)]
)
def test_ratio_gives_none_without_both_figures(
    numerator: float | None, denominator: float | None
) -> None:
    assert _ratio(numerator, denominator) is None


# --- _dividends_last_year -----------------------------------------------------------------------


def _paid(*days_ago: int, tz: str | None = "UTC") -> Any:
    now = pd.Timestamp.now(tz=tz)
    index = pd.DatetimeIndex([now - pd.Timedelta(days=d) for d in days_ago])
    return types.SimpleNamespace(dividends=pd.Series([0.5] * len(days_ago), index=index))


def test_counts_only_payments_in_the_last_twelve_months() -> None:
    assert _dividends_last_year(_paid(10, 100, 200, 400, 800)) == 3


def test_counts_nothing_without_payments() -> None:
    empty = types.SimpleNamespace(
        dividends=pd.Series([], dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
    )
    assert _dividends_last_year(empty) == 0


def test_works_with_naive_timestamps() -> None:
    assert _dividends_last_year(_paid(5, 50, tz=None)) == 2


def test_a_failing_lookup_counts_zero() -> None:
    assert _dividends_last_year(types.SimpleNamespace(dividends=None)) == 0
    assert _dividends_last_year(object()) == 0


def test_the_count_is_an_int() -> None:
    assert type(_dividends_last_year(_paid(1))) is int


# --- load_fundamentals --------------------------------------------------------------------------


def test_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    load_fundamentals("SAP.DE")
    assert ticker.symbol == "SAP.DE"


@pytest.mark.parametrize("info", [{}, None, {"quoteType": ""}, {"quoteType": None}, {"a": 1}])
def test_nothing_on_record_gives_none(ticker: FakeTickerObject, info: Any) -> None:
    ticker.info = info
    assert load_fundamentals("X") is None


def test_only_a_quote_type_gives_empty_figures(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    assert load_fundamentals("X") == Fundamentals()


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
    result = load_fundamentals("AAPL")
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
    result = load_fundamentals("X")
    assert result is not None
    assert getattr(result, field) == expected


def test_debt_to_equity_is_turned_into_a_ratio(ticker: FakeTickerObject) -> None:
    ticker.info = {**BASE, "debtToEquity": 50.0}
    result = load_fundamentals("X")
    assert result is not None
    assert result.debt_to_equity == 0.5


def test_free_cash_flow_needs_both_figures(ticker: FakeTickerObject) -> None:
    ticker.info = {**BASE, "freeCashflow": 100.0}
    result = load_fundamentals("X")
    assert result is not None
    assert result.free_cash_flow_per_share is None
    ticker.info = {**BASE, "freeCashflow": 100.0, "sharesOutstanding": 0}
    result = load_fundamentals("X")
    assert result is not None
    assert result.free_cash_flow_per_share is None


@pytest.mark.parametrize("value", ["12", "n/a", None, True, float("nan"), [1]])
def test_unusable_numbers_become_none(ticker: FakeTickerObject, value: Any) -> None:
    ticker.info = {**BASE, "marketCap": value, "beta": value}
    result = load_fundamentals("X")
    assert result is not None
    assert result.market_cap is None
    assert result.beta is None


@pytest.mark.parametrize(("currency", "expected"), [("EUR", "EUR"), (None, ""), ("", "")])
def test_currency_is_text(ticker: FakeTickerObject, currency: Any, expected: str) -> None:
    ticker.info = {**BASE, "currency": currency}
    result = load_fundamentals("X")
    assert result is not None
    assert result.currency == expected


def test_dividends_in_the_last_year_are_counted(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    now = pd.Timestamp.now(tz="UTC")
    index = pd.DatetimeIndex([now - pd.Timedelta(days=d) for d in (30, 120, 500)])
    ticker.dividends = pd.Series([0.1, 0.1, 0.1], index=index)
    result = load_fundamentals("X")
    assert result is not None
    assert result.dividends_last_year == 2


def test_missing_dividends_count_zero(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    ticker.dividends = None
    result = load_fundamentals("X")
    assert result is not None
    assert result.dividends_last_year == 0


def test_an_unreachable_vendor_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    error = OSError("down")
    module = types.ModuleType("yfinance")
    module.Ticker = lambda symbol: RaisingInfo(error)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    with pytest.raises(MarketDataError, match="could not load the figures") as caught:
        load_fundamentals("X")
    assert caught.value.__cause__ is error


def test_a_failing_constructor_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(symbol: str) -> None:
        raise RuntimeError("bad symbol")

    module = types.ModuleType("yfinance")
    module.Ticker = boom  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    with pytest.raises(MarketDataError):
        load_fundamentals("X")


def test_module_exposes_the_loader() -> None:
    assert fundamentals.load_fundamentals is load_fundamentals
