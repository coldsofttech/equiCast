from datetime import date

import pytest

from equicast.errors import MarketDataError
from equicast.market import Dividend
from equicast.market.providers.yfinance._dividends import _load_dividends

from .conftest import FakeTickerObject

pd = pytest.importorskip("pandas")


def _series(*pairs: tuple[str, object]) -> object:
    return pd.Series(
        [amount for _, amount in pairs], index=pd.DatetimeIndex([day for day, _ in pairs])
    )


def test_dividends_are_listed_with_date_and_amount(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = _series(("2026-01-15", 0.25), ("2026-04-15", 0.3))
    assert _load_dividends("AAPL") == [
        Dividend(date(2026, 1, 15), 0.25),
        Dividend(date(2026, 4, 15), 0.3),
    ]


def test_the_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    _load_dividends("SAP.DE")
    assert ticker.symbol == "SAP.DE"


def test_order_is_kept(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = _series(("2025-01-01", 1.0), ("2026-01-01", 2.0))
    assert [d.amount for d in _load_dividends("X")] == [1.0, 2.0]


def test_the_exchange_calendar_day_is_used(ticker: FakeTickerObject) -> None:
    index = pd.DatetimeIndex(["2026-03-02 23:30"], tz="America/New_York")
    ticker.results["get_dividends"] = pd.Series([0.5], index=index)
    assert _load_dividends("X")[0].date == date(2026, 3, 2)


def test_amounts_are_floats(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = _series(("2026-01-15", 1))
    [dividend] = _load_dividends("X")
    assert type(dividend.amount) is float


def test_zero_and_negative_amounts_are_skipped(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = _series(
        ("2026-01-01", 0.0), ("2026-02-01", -1.0), ("2026-03-01", 0.5)
    )
    assert _load_dividends("X") == [Dividend(date(2026, 3, 1), 0.5)]


def test_nan_amounts_are_skipped(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = _series(("2026-01-01", float("nan")), ("2026-02-01", 0.5))
    assert _load_dividends("X") == [Dividend(date(2026, 2, 1), 0.5)]


def test_no_data_gives_an_empty_list(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = None
    assert _load_dividends("X") == []


def test_an_empty_series_gives_an_empty_list(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = pd.Series([], dtype=float, index=pd.DatetimeIndex([]))
    assert _load_dividends("X") == []


def test_a_vendor_failure_raises(ticker: FakeTickerObject) -> None:
    error = OSError("down")
    ticker.fail["get_dividends"] = error
    with pytest.raises(MarketDataError, match="could not load the dividends") as caught:
        _load_dividends("X")
    assert caught.value.__cause__ is error


def test_unusable_data_raises(ticker: FakeTickerObject) -> None:
    ticker.results["get_dividends"] = [1, 2, 3]  # has no .items()
    with pytest.raises(MarketDataError):
        _load_dividends("X")
