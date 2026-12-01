import dataclasses
import typing
from datetime import date, datetime

import pytest

from equicast_market.models import (
    EarningsEvent,
    IntradayBar,
    IntradaySeries,
    MarketEvent,
    RatingEvent,
    SplitEvent,
)
from equicast_market.models.market_event import MarketEvent as DirectMarketEvent

DAY = date(2026, 3, 1)


def test_earnings_event_defaults() -> None:
    event = EarningsEvent(DAY)
    assert event.date == DAY
    assert event.eps_estimate is None
    assert event.reported_eps is None
    assert event.surprise_pct is None


def test_earnings_event_with_results() -> None:
    event = EarningsEvent(DAY, 1.0, 1.1, 10.0)
    assert (event.eps_estimate, event.reported_eps, event.surprise_pct) == (1.0, 1.1, 10.0)


def test_rating_event_defaults() -> None:
    event = RatingEvent(DAY, "Acme Securities")
    assert event.firm == "Acme Securities"
    for field in ("action", "from_grade", "to_grade", "price_target_action"):
        assert getattr(event, field) == ""
    assert event.prior_price_target is None
    assert event.current_price_target is None


def test_rating_event_requires_firm() -> None:
    with pytest.raises(TypeError):
        RatingEvent(DAY)  # type: ignore[call-arg]


def test_rating_event_with_values() -> None:
    event = RatingEvent(DAY, "Acme", "up", "Hold", "Buy", "Raises", 100.0, 120.0)
    assert (event.from_grade, event.to_grade) == ("Hold", "Buy")
    assert (event.prior_price_target, event.current_price_target) == (100.0, 120.0)


def test_split_event_ratio() -> None:
    assert SplitEvent(DAY, 4.0).ratio == 4.0
    assert SplitEvent(DAY, 0.5).ratio == 0.5


def test_split_event_requires_ratio() -> None:
    with pytest.raises(TypeError):
        SplitEvent(DAY)  # type: ignore[call-arg]


def test_market_event_is_a_union_of_the_three_events() -> None:
    assert set(typing.get_args(MarketEvent)) == {EarningsEvent, RatingEvent, SplitEvent}
    assert DirectMarketEvent == MarketEvent


@pytest.mark.parametrize(
    "event", [EarningsEvent(DAY), RatingEvent(DAY, "Acme"), SplitEvent(DAY, 2.0)]
)
def test_events_match_the_union_and_are_immutable(event: MarketEvent) -> None:
    assert isinstance(event, MarketEvent)
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.date = date(2020, 1, 1)  # type: ignore[misc]


def test_events_of_different_kinds_are_not_equal() -> None:
    assert EarningsEvent(DAY) != SplitEvent(DAY, 1.0)  # type: ignore[comparison-overlap]


def test_intraday_bar_holds_ohlcv() -> None:
    when = datetime(2026, 3, 1, 15)
    bar = IntradayBar(when, 1.0, 3.0, 0.5, 2.0, 100.0)
    assert bar.time == when
    assert (bar.open, bar.high, bar.low, bar.close, bar.volume) == (1.0, 3.0, 0.5, 2.0, 100.0)


def test_intraday_bar_is_immutable() -> None:
    bar = IntradayBar(datetime(2026, 3, 1, 15), 1, 1, 1, 1, 1)
    with pytest.raises(dataclasses.FrozenInstanceError):
        bar.close = 5.0  # type: ignore[misc]


def test_intraday_series_defaults() -> None:
    series = IntradaySeries()
    assert series.bars == []
    assert series.session_start is None
    assert series.session_end is None


def test_intraday_series_default_bars_are_not_shared() -> None:
    first, second = IntradaySeries(), IntradaySeries()
    first.bars.append(IntradayBar(datetime(2026, 3, 1, 15), 1, 1, 1, 1, 1))
    assert second.bars == []


def test_intraday_series_with_session() -> None:
    bar = IntradayBar(datetime(2026, 3, 1, 15), 1, 1, 1, 1, 1)
    start, end = datetime(2026, 3, 1, 14, 30), datetime(2026, 3, 1, 21)
    series = IntradaySeries([bar], start, end)
    assert series.bars == [bar]
    assert (series.session_start, series.session_end) == (start, end)


def test_intraday_series_is_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        IntradaySeries().bars = []  # type: ignore[misc]
