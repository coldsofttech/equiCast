from datetime import date
from typing import Any

import pytest

from equicast_market import EarningsEvent, MarketDataError, RatingEvent, SplitEvent
from equicast_market.providers.yfinance.events import (
    _day,
    _earnings,
    _quote_type,
    _ratings,
    _splits,
    load_events,
)

from .conftest import FakeTickerObject

pd = pytest.importorskip("pandas")

NAN = float("nan")


def _earnings_frame(*rows: tuple[str, Any, Any, Any]) -> Any:
    return pd.DataFrame(
        {
            "EPS Estimate": [r[1] for r in rows],
            "Reported EPS": [r[2] for r in rows],
            "Surprise(%)": [r[3] for r in rows],
        },
        index=pd.DatetimeIndex([r[0] for r in rows]),
    )


def _ratings_frame(*rows: dict[str, Any], days: list[str]) -> Any:
    return pd.DataFrame(rows, index=pd.DatetimeIndex(days))


def _splits_series(*pairs: tuple[str, Any]) -> Any:
    return pd.Series([r for _, r in pairs], index=pd.DatetimeIndex([d for d, _ in pairs]))


# --- helpers ------------------------------------------------------------------------------------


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


# --- load_events --------------------------------------------------------------------------------


def _equity(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    ticker.results["get_earnings_dates"] = _earnings_frame(("2026-04-30", 1.5, None, None))
    ticker.results["get_upgrades_downgrades"] = _ratings_frame(
        {"Firm": "Acme", "Action": "up"}, days=["2026-02-01"]
    )
    ticker.results["get_splits"] = _splits_series(("2020-08-31", 4.0))


def test_equity_events_are_merged_and_sorted_oldest_first(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    events = load_events("AAPL")
    assert [type(event) for event in events] == [SplitEvent, RatingEvent, EarningsEvent]
    assert [event.date for event in events] == [
        date(2020, 8, 31),
        date(2026, 2, 1),
        date(2026, 4, 30),
    ]


def test_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    load_events("SAP.DE")
    assert ticker.symbol == "SAP.DE"


def test_earnings_are_requested_with_the_limit(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    load_events("AAPL")
    assert ("get_earnings_dates", {"limit": 100}) in ticker.calls


def test_an_etf_gets_no_earnings(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = {"quoteType": "ETF"}
    events = load_events("SPY")
    assert not ticker.called("get_earnings_dates")
    assert {type(event) for event in events} == {SplitEvent, RatingEvent}


def test_a_mutual_fund_gets_neither_earnings_nor_splits(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = {"quoteType": "MUTUALFUND"}
    events = load_events("VFIAX")
    assert not ticker.called("get_earnings_dates")
    assert not ticker.called("get_splits")
    assert {type(event) for event in events} == {RatingEvent}


def test_a_lower_case_quote_type_is_recognised(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = {"quoteType": "etf"}
    load_events("SPY")
    assert not ticker.called("get_earnings_dates")


def test_an_unknown_quote_type_still_asks_for_everything(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = None
    load_events("X")
    assert ticker.called("get_earnings_dates")
    assert ticker.called("get_splits")
    assert ticker.called("get_upgrades_downgrades")


@pytest.mark.parametrize("empty", [None, pd.DataFrame(), pd.Series([], dtype=float)])
def test_a_kind_with_no_data_is_left_out(ticker: FakeTickerObject, empty: Any) -> None:
    _equity(ticker)
    ticker.results["get_upgrades_downgrades"] = empty
    ticker.results["get_splits"] = empty
    assert [type(event) for event in load_events("X")] == [EarningsEvent]


def test_no_data_at_all_gives_an_empty_list(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    assert load_events("X") == []


def test_one_failing_kind_is_skipped(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.fail["get_splits"] = OSError("down")
    assert [type(event) for event in load_events("X")] == [RatingEvent, EarningsEvent]


def test_every_kind_failing_raises(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    for name in ("get_earnings_dates", "get_upgrades_downgrades", "get_splits"):
        ticker.fail[name] = OSError("down")
    with pytest.raises(MarketDataError, match="could not load the events"):
        load_events("X")


def test_a_fund_with_every_requested_kind_failing_raises(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "MUTUALFUND"}
    ticker.fail["get_upgrades_downgrades"] = OSError("down")
    with pytest.raises(MarketDataError):
        load_events("X")


def test_a_failing_conversion_counts_as_a_failure(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "MUTUALFUND"}
    ticker.results["get_upgrades_downgrades"] = pd.DataFrame({"x": [1]}, index=[1])  # bad index
    with pytest.raises(MarketDataError):
        load_events("X")


def test_events_on_the_same_day_keep_their_order(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.results["get_upgrades_downgrades"] = _ratings_frame(
        {"Firm": "A"}, {"Firm": "B"}, days=["2026-02-01", "2026-02-01"]
    )
    ticker.results["get_splits"] = None
    ticker.results["get_earnings_dates"] = None
    assert [event.firm for event in load_events("X")] == ["A", "B"]  # type: ignore[union-attr]
