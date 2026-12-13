"""More events tests: load."""

from datetime import date
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import EarningsEvent, RatingEvent, SplitEvent
from equicast.market.providers.yfinance._events import _load_events

from .conftest import FakeTickerObject
from .events_helpers import _earnings_frame, _ratings_frame, _splits_series, pd


def _equity(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    ticker.results["get_earnings_dates"] = _earnings_frame(("2026-04-30", 1.5, None, None))
    ticker.results["get_upgrades_downgrades"] = _ratings_frame(
        {"Firm": "Acme", "Action": "up"}, days=["2026-02-01"]
    )
    ticker.results["get_splits"] = _splits_series(("2020-08-31", 4.0))


def test_equity_events_are_merged_and_sorted_oldest_first(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    events = _load_events("AAPL")
    assert [type(event) for event in events] == [SplitEvent, RatingEvent, EarningsEvent]
    assert [event.date for event in events] == [
        date(2020, 8, 31),
        date(2026, 2, 1),
        date(2026, 4, 30),
    ]


def test_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    _load_events("SAP.DE")
    assert ticker.symbol == "SAP.DE"


def test_earnings_are_requested_with_the_limit(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    _load_events("AAPL")
    assert ("get_earnings_dates", {"limit": 100}) in ticker.calls


def test_an_etf_gets_no_earnings(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = {"quoteType": "ETF"}
    events = _load_events("SPY")
    assert not ticker.called("get_earnings_dates")
    assert {type(event) for event in events} == {SplitEvent, RatingEvent}


def test_a_mutual_fund_gets_neither_earnings_nor_splits(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = {"quoteType": "MUTUALFUND"}
    events = _load_events("VFIAX")
    assert not ticker.called("get_earnings_dates")
    assert not ticker.called("get_splits")
    assert {type(event) for event in events} == {RatingEvent}


def test_a_lower_case_quote_type_is_recognised(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = {"quoteType": "etf"}
    _load_events("SPY")
    assert not ticker.called("get_earnings_dates")


def test_an_unknown_quote_type_still_asks_for_everything(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.info = None
    _load_events("X")
    assert ticker.called("get_earnings_dates")
    assert ticker.called("get_splits")
    assert ticker.called("get_upgrades_downgrades")


@pytest.mark.parametrize("empty", [None, pd.DataFrame(), pd.Series([], dtype=float)])
def test_a_kind_with_no_data_is_left_out(ticker: FakeTickerObject, empty: Any) -> None:
    _equity(ticker)
    ticker.results["get_upgrades_downgrades"] = empty
    ticker.results["get_splits"] = empty
    assert [type(event) for event in _load_events("X")] == [EarningsEvent]


def test_no_data_at_all_gives_an_empty_list(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    assert _load_events("X") == []


def test_one_failing_kind_is_skipped(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.fail["get_splits"] = OSError("down")
    assert [type(event) for event in _load_events("X")] == [RatingEvent, EarningsEvent]


def test_every_kind_failing_raises(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    for name in ("get_earnings_dates", "get_upgrades_downgrades", "get_splits"):
        ticker.fail[name] = OSError("down")
    with pytest.raises(MarketDataError, match="could not load the events"):
        _load_events("X")


def test_a_fund_with_every_requested_kind_failing_raises(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "MUTUALFUND"}
    ticker.fail["get_upgrades_downgrades"] = OSError("down")
    with pytest.raises(MarketDataError):
        _load_events("X")


def test_a_failing_conversion_counts_as_a_failure(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "MUTUALFUND"}
    ticker.results["get_upgrades_downgrades"] = pd.DataFrame({"x": [1]}, index=[1])  # bad index
    with pytest.raises(MarketDataError):
        _load_events("X")


def test_events_on_the_same_day_keep_their_order(ticker: FakeTickerObject) -> None:
    _equity(ticker)
    ticker.results["get_upgrades_downgrades"] = _ratings_frame(
        {"Firm": "A"}, {"Firm": "B"}, days=["2026-02-01", "2026-02-01"]
    )
    ticker.results["get_splits"] = None
    ticker.results["get_earnings_dates"] = None
    assert [event.firm for event in _load_events("X")] == ["A", "B"]  # type: ignore[union-attr]
