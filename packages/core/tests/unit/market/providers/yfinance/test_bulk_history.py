"""Recent history loading."""

from datetime import UTC, date, datetime
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import PriceBar
from equicast.market._settings import _CHART_PATH, _HISTORY_DAYS
from equicast.market.providers.yfinance._bulk import _at, _load_recent_history

from .bulk_helpers import _chart, _stamp
from .conftest import QUERY1, FakeYfData

pytestmark = pytest.mark.usefixtures("yf_data", "sleeps")


def test_at_returns_floats() -> None:
    assert _at([1, 2.5], 0) == 1.0
    assert type(_at([1], 0)) is float
    assert _at([1, 2.5], 1) == 2.5


@pytest.mark.parametrize(
    ("values", "index"),
    [
        (None, 0),
        ("12", 0),
        ((1, 2), 0),
        ({"a": 1}, 0),
        ([1], 1),
        ([1], 5),
        ([None], 0),
        (["1"], 0),
        ([float("nan")], 0),
    ],
)
def test_at_gives_none_for_unusable_input(values: Any, index: int) -> None:
    assert _at(values, index) is None


def test_at_treats_a_boolean_as_a_number() -> None:
    # bool is an int, so it is accepted; documenting the current behaviour.
    assert _at([True], 0) == 1.0


def test_history_request_covers_about_a_year(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [{}]
    before = int(datetime.now(UTC).timestamp())
    _load_recent_history("AAPL")
    url, params = yf_data.calls[0]
    assert url == f"{QUERY1}{_CHART_PATH}AAPL"
    assert params is not None
    assert params["interval"] == "1d"
    assert params["includeAdjustedClose"] == "true"
    assert params["period2"] - before in range(0, 5)
    assert params["period2"] - params["period1"] == _HISTORY_DAYS * 86400


def test_history_builds_bars(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart(
            [_stamp(2026, 3, 2), _stamp(2026, 3, 3)],
            close=[10.0, 11.0],
            open_=[9.0, 10.0],
            high=[12.0, 13.0],
            low=[8.0, 9.5],
            volume=[100, 200],
            adjclose=[10.0, 11.0],
        )
    ]
    assert _load_recent_history("AAPL") == [
        PriceBar(date(2026, 3, 2), 9.0, 12.0, 8.0, 10.0, 100.0),
        PriceBar(date(2026, 3, 3), 10.0, 13.0, 9.5, 11.0, 200.0),
    ]


def test_history_adjusts_every_price_by_the_close_factor(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart(
            [_stamp(2026, 3, 2)],
            close=[10.0],
            open_=[8.0],
            high=[12.0],
            low=[6.0],
            volume=[100],
            adjclose=[5.0],
        )
    ]
    [bar] = _load_recent_history("AAPL")
    assert (bar.open, bar.high, bar.low, bar.close) == (4.0, 6.0, 3.0, 5.0)
    assert bar.volume == 100.0


def test_history_uses_the_close_when_there_is_no_adjusted_close(
    yf_data: type[FakeYfData],
) -> None:
    yf_data.script = [
        _chart([_stamp(2026, 3, 2)], close=[10.0], open_=[9.0], high=[11.0], low=[8.0])
    ]
    [bar] = _load_recent_history("AAPL")
    assert (bar.open, bar.high, bar.low, bar.close) == (9.0, 11.0, 8.0, 10.0)


def test_history_fills_missing_prices_with_the_close(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2)], close=[10.0], adjclose=[5.0])]
    [bar] = _load_recent_history("AAPL")
    assert (bar.open, bar.high, bar.low, bar.close, bar.volume) == (5.0, 5.0, 5.0, 5.0, 0.0)


def test_history_skips_bars_without_a_usable_close(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart(
            [_stamp(2026, 3, 2), _stamp(2026, 3, 3), _stamp(2026, 3, 4), _stamp(2026, 3, 5)],
            close=[None, 0.0, -1.0, 4.0],
            adjclose=[1.0, 1.0, 1.0, 4.0],
        )
    ]
    assert [bar.day for bar in _load_recent_history("AAPL")] == [date(2026, 3, 5)]


def test_history_skips_bars_without_an_adjusted_close(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart([_stamp(2026, 3, 2), _stamp(2026, 3, 3)], close=[4.0, 5.0], adjclose=[None, 5.0])
    ]
    assert [bar.day for bar in _load_recent_history("AAPL")] == [date(2026, 3, 3)]


def test_history_skips_nan_closes(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2)], close=[float("nan")])]
    assert _load_recent_history("AAPL") == []


def test_history_ignores_timestamps_beyond_the_values(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2), _stamp(2026, 3, 3)], close=[4.0])]
    assert len(_load_recent_history("AAPL")) == 1


def test_history_uses_the_utc_date(yf_data: type[FakeYfData]) -> None:
    late = int(datetime(2026, 3, 2, 23, 30, tzinfo=UTC).timestamp())
    yf_data.script = [_chart([late], close=[4.0])]
    assert _load_recent_history("AAPL")[0].day == date(2026, 3, 2)


def test_history_keeps_vendor_order(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2), _stamp(2026, 3, 3)], close=[1.0, 2.0])]
    assert [bar.close for bar in _load_recent_history("AAPL")] == [1.0, 2.0]


@pytest.mark.parametrize(
    "body",
    [
        None,
        {},
        {"chart": None},
        {"chart": {}},
        {"chart": {"result": None}},
        {"chart": {"result": []}},
        {"chart": {"result": [{}]}},
        {"chart": {"result": [{"timestamp": None, "indicators": None}]}},
    ],
)
def test_history_is_empty_without_data(yf_data: type[FakeYfData], body: Any) -> None:
    yf_data.script = [body]
    assert _load_recent_history("AAPL") == []


def test_history_is_empty_for_an_unknown_symbol(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [Exception("404")]
    assert _load_recent_history("NOPE") == []


def test_history_errors_propagate(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [OSError("x")] * 3
    with pytest.raises(MarketDataError):
        _load_recent_history("AAPL")
