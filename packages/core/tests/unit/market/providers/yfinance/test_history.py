from datetime import date
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import PriceBar
from equicast.market.providers.yfinance._history import _load_history

from .conftest import FakeTickerObject

pd = pytest.importorskip("pandas")

NAN = float("nan")


def _frame(rows: list[tuple[str, Any, Any, Any, Any, Any]]) -> Any:
    return pd.DataFrame(
        {
            "Open": [r[1] for r in rows],
            "High": [r[2] for r in rows],
            "Low": [r[3] for r in rows],
            "Close": [r[4] for r in rows],
            "Volume": [r[5] for r in rows],
        },
        index=pd.DatetimeIndex([r[0] for r in rows]),
    )


def test_bars_are_built_from_the_frame(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(
        [("2026-03-02", 1.0, 3.0, 0.5, 2.0, 100), ("2026-03-03", 2.0, 4.0, 1.5, 3.0, 200)]
    )
    assert _load_history("AAPL") == [
        PriceBar(date(2026, 3, 2), 1.0, 3.0, 0.5, 2.0, 100.0),
        PriceBar(date(2026, 3, 3), 2.0, 4.0, 1.5, 3.0, 200.0),
    ]


def test_symbol_and_adjusted_full_history_are_requested(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame([])
    _load_history("SAP.DE")
    assert ticker.symbol == "SAP.DE"
    assert ticker.calls == [("history", {"period": "max", "auto_adjust": True})]


def test_values_are_floats(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame([("2026-03-02", 1, 3, 1, 2, 100)])
    [bar] = _load_history("X")
    for value in (bar.open, bar.high, bar.low, bar.close, bar.volume):
        assert type(value) is float


def test_bars_without_a_close_are_dropped(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(
        [("2026-03-02", 1.0, 1.0, 1.0, NAN, 0), ("2026-03-03", 2.0, 2.0, 2.0, 2.0, 5)]
    )
    assert [bar.day for bar in _load_history("X")] == [date(2026, 3, 3)]


def test_the_exchange_calendar_day_is_used(ticker: FakeTickerObject) -> None:
    frame = _frame([("2026-03-02 23:30", 1, 1, 1, 1, 1)])
    frame.index = frame.index.tz_localize("America/New_York")
    ticker.results["history"] = frame
    assert _load_history("X")[0].day == date(2026, 3, 2)


def test_order_is_kept(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(
        [("2026-03-02", 1, 1, 1, 1, 1), ("2026-03-03", 1, 1, 1, 2, 1)]
    )
    assert [bar.close for bar in _load_history("X")] == [1.0, 2.0]


def test_an_empty_frame_gives_an_empty_list(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame([])
    assert _load_history("X") == []


def test_a_vendor_failure_raises(ticker: FakeTickerObject) -> None:
    error = OSError("down")
    ticker.fail["history"] = error
    with pytest.raises(MarketDataError, match="could not load the price history") as caught:
        _load_history("X")
    assert caught.value.__cause__ is error


def test_a_frame_missing_columns_raises(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = pd.DataFrame(
        {"Open": [1.0]}, index=pd.DatetimeIndex(["2026-03-02"])
    )
    with pytest.raises(MarketDataError):
        _load_history("X")


def test_no_frame_raises(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = None
    with pytest.raises(MarketDataError):
        _load_history("X")
