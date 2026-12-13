from datetime import date
from typing import Any

import pytest

from equicast.market import EarningsEvent, RatingEvent, SplitEvent
from equicast.market.providers.yfinance._events import (
    _day,
    _earnings,
    _quote_type,
    _ratings,
    _splits,
)

from .events_helpers import _earnings_frame, _ratings_frame, _splits_series, pd

NAN = float("nan")


def test_day_is_the_calendar_date() -> None:
    assert _day(pd.Timestamp("2026-03-02 23:30")) == date(2026, 3, 2)


def test_day_uses_the_exchange_time_zone() -> None:
    stamp = pd.Timestamp("2026-03-02 23:30", tz="America/New_York")
    assert _day(stamp) == date(2026, 3, 2)


@pytest.mark.parametrize(
    ("info", "expected"),
    [
        ({"quoteType": "etf"}, "ETF"),
        ({"quoteType": "EQUITY"}, "EQUITY"),
        ({"quoteType": None}, ""),
        ({}, ""),
        (None, ""),
    ],
)
def test_quote_type_is_upper_case(info: Any, expected: str) -> None:
    assert _quote_type(type("T", (), {"info": info})()) == expected


def test_a_failing_quote_type_lookup_gives_an_empty_one() -> None:
    class Broken:
        @property
        def info(self) -> Any:
            raise OSError("down")

    assert _quote_type(Broken()) == ""


def test_earnings_rows_become_events() -> None:
    frame = _earnings_frame(("2026-04-30", 1.5, 1.6, 6.7), ("2026-07-30", 1.7, NAN, NAN))
    assert _earnings(frame) == [
        EarningsEvent(date(2026, 4, 30), 1.5, 1.6, 6.7),
        EarningsEvent(date(2026, 7, 30), 1.7, None, None),
    ]


def test_ratings_rows_become_events() -> None:
    frame = _ratings_frame(
        {
            "Firm": " Acme ",
            "Action": "up",
            "FromGrade": "Hold",
            "ToGrade": "Buy",
            "priceTargetAction": "Raises",
            "priorPriceTarget": 100.0,
            "currentPriceTarget": 120.0,
        },
        days=["2026-03-01"],
    )
    assert _ratings(frame) == [
        RatingEvent(date(2026, 3, 1), "Acme", "up", "Hold", "Buy", "Raises", 100.0, 120.0)
    ]


def test_a_zero_price_target_means_none() -> None:
    frame = _ratings_frame(
        {"Firm": "A", "priorPriceTarget": 0.0, "currentPriceTarget": 50.0}, days=["2026-03-01"]
    )
    [event] = _ratings(frame)
    assert isinstance(event, RatingEvent)
    assert event.prior_price_target is None
    assert event.current_price_target == 50.0


def test_missing_rating_columns_are_empty() -> None:
    frame = _ratings_frame({"Firm": "A"}, days=["2026-03-01"])
    assert _ratings(frame) == [RatingEvent(date(2026, 3, 1), "A")]


def test_splits_series_becomes_events() -> None:
    assert _splits(_splits_series(("2020-08-31", 4.0), ("2014-06-09", 7.0))) == [
        SplitEvent(date(2020, 8, 31), 4.0),
        SplitEvent(date(2014, 6, 9), 7.0),
    ]


@pytest.mark.parametrize("ratio", [0, 0.0, NAN, None, "x"])
def test_splits_without_a_usable_ratio_are_skipped(ratio: Any) -> None:
    assert _splits(_splits_series(("2020-08-31", ratio))) == []
