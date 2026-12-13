from datetime import datetime
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import IntradayBar, IntradaySeries
from equicast.market._settings import _INTRADAY_PERIODS
from equicast.market.providers.yfinance._intraday import _load_intraday

from .conftest import FakeTickerObject

pd = pytest.importorskip("pandas")

NAN = float("nan")
ZONE = "America/New_York"


def _frame(rows: list[tuple[str, Any, Any, Any, Any, Any]]) -> Any:
    return pd.DataFrame(
        {
            "Open": [r[1] for r in rows],
            "High": [r[2] for r in rows],
            "Low": [r[3] for r in rows],
            "Close": [r[4] for r in rows],
            "Volume": [r[5] for r in rows],
        },
        index=pd.DatetimeIndex([r[0] for r in rows], tz=ZONE),
    )


def _session(start: str, end: str) -> dict[str, Any]:
    return {
        "currentTradingPeriod": {
            "regular": {"start": pd.Timestamp(start, tz=ZONE), "end": pd.Timestamp(end, tz=ZONE)}
        }
    }


ROWS = [
    ("2026-03-02 09:00", 1.0, 2.0, 0.5, 1.5, 10),
    ("2026-03-02 10:00", 1.5, 2.5, 1.0, 2.0, 20),
]


def test_periods() -> None:
    assert _INTRADAY_PERIODS == {"1h": "6mo", "5m": "60d"}


def test_bars_are_built_from_the_frame(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    bars = _load_intraday("AAPL").bars
    assert [(b.open, b.high, b.low, b.close, b.volume) for b in bars] == [
        (1.0, 2.0, 0.5, 1.5, 10.0),
        (1.5, 2.5, 1.0, 2.0, 20.0),
    ]
    assert [b.time for b in bars] == [
        pd.Timestamp("2026-03-02 09:00", tz=ZONE).to_pydatetime(),
        pd.Timestamp("2026-03-02 10:00", tz=ZONE).to_pydatetime(),
    ]
    assert all(isinstance(b, IntradayBar) for b in bars)


def test_bar_times_are_timezone_aware_datetimes(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    for bar in _load_intraday("AAPL").bars:
        assert type(bar.time) is datetime
        assert bar.time.tzinfo is not None


def test_values_are_floats(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame([("2026-03-02 09:00", 1, 3, 1, 2, 100)])
    [bar] = _load_intraday("X").bars
    for value in (bar.open, bar.high, bar.low, bar.close, bar.volume):
        assert type(value) is float


@pytest.mark.parametrize(("interval", "period"), [("1h", "6mo"), ("5m", "60d")])
def test_request_uses_the_period_for_the_interval(
    ticker: FakeTickerObject, interval: str, period: str
) -> None:
    ticker.results["history"] = _frame(ROWS)
    _load_intraday("SAP.DE", interval)
    assert ticker.symbol == "SAP.DE"
    assert ticker.calls == [
        (
            "history",
            {"period": period, "interval": interval, "auto_adjust": True, "prepost": True},
        )
    ]


def test_the_default_interval_is_hourly(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    _load_intraday("X")
    assert ticker.calls[0][1]["interval"] == "1h"


@pytest.mark.parametrize("interval", ["1d", "15m", "", "1H", "1h "])
def test_an_unsupported_interval_raises_without_a_request(
    ticker: FakeTickerObject, interval: str
) -> None:
    with pytest.raises(MarketDataError, match="unsupported intraday interval"):
        _load_intraday("X", interval)
    assert ticker.calls == []


def test_bars_without_a_close_are_dropped(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(
        [("2026-03-02 09:00", 1, 1, 1, NAN, 0), ("2026-03-02 10:00", 2, 2, 2, 2, 5)]
    )
    assert len(_load_intraday("X").bars) == 1


def test_the_latest_regular_session_is_attached(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    ticker.history_metadata = _session("2026-03-02 09:30", "2026-03-02 16:00")
    series = _load_intraday("X")
    assert series.session_start == pd.Timestamp("2026-03-02 09:30", tz=ZONE).to_pydatetime()
    assert series.session_end == pd.Timestamp("2026-03-02 16:00", tz=ZONE).to_pydatetime()
    assert type(series.session_start) is datetime


def test_a_session_of_a_later_day_is_not_attached(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    ticker.history_metadata = _session("2026-03-03 09:30", "2026-03-03 16:00")
    series = _load_intraday("X")
    assert (series.session_start, series.session_end) == (None, None)


def test_a_session_ending_at_the_last_bar_is_not_attached(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    ticker.history_metadata = _session("2026-03-02 08:00", "2026-03-02 10:00")
    assert _load_intraday("X").session_start is None


def test_a_session_starting_at_the_last_bar_is_attached(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    ticker.history_metadata = _session("2026-03-02 10:00", "2026-03-02 16:00")
    assert _load_intraday("X").session_start is not None


@pytest.mark.parametrize(
    "metadata",
    [
        {},
        {"currentTradingPeriod": None},
        {"currentTradingPeriod": {}},
        {"currentTradingPeriod": {"regular": None}},
        {"currentTradingPeriod": {"regular": {}}},
        {"currentTradingPeriod": {"regular": {"start": None, "end": None}}},
    ],
)
def test_no_session_leaves_the_series_without_one(
    ticker: FakeTickerObject, metadata: dict[str, Any]
) -> None:
    ticker.results["history"] = _frame(ROWS)
    ticker.history_metadata = metadata
    series = _load_intraday("X")
    assert len(series.bars) == 2
    assert (series.session_start, series.session_end) == (None, None)


def test_a_session_without_bars_is_not_attached(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame([])
    ticker.history_metadata = _session("2026-03-02 09:30", "2026-03-02 16:00")
    assert _load_intraday("X") == IntradaySeries()


def test_a_vendor_failure_raises(ticker: FakeTickerObject) -> None:
    error = OSError("down")
    ticker.fail["history"] = error
    with pytest.raises(MarketDataError, match="could not load the intraday prices") as caught:
        _load_intraday("X")
    assert caught.value.__cause__ is error


def test_a_failing_metadata_lookup_raises(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = _frame(ROWS)
    ticker.history_metadata = None
    with pytest.raises(MarketDataError):
        _load_intraday("X")


def test_a_frame_missing_columns_raises(ticker: FakeTickerObject) -> None:
    ticker.results["history"] = pd.DataFrame({"Open": [1.0]})
    with pytest.raises(MarketDataError):
        _load_intraday("X")
