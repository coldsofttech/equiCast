"""Tests for telling delisted symbols from live ones."""

from __future__ import annotations

from datetime import date, timedelta

from equicast.errors import MarketDataError
from equicast.holdings._delisting import _is_delisted
from equicast.market import PriceBar

TODAY = date(2026, 12, 15)


def _bar(day: date) -> PriceBar:
    return PriceBar(day=day, open=1, high=1, low=1, close=1, volume=1)


def test_no_bars_is_delisted() -> None:
    assert _is_delisted(lambda _: [], "RNO.L", TODAY) is True


def test_stale_last_bar_is_delisted() -> None:
    bars = [_bar(TODAY - timedelta(days=130))]
    assert _is_delisted(lambda _: bars, "EA", TODAY) is True


def test_recent_bar_is_live() -> None:
    bars = [_bar(TODAY - timedelta(days=3))]
    assert _is_delisted(lambda _: bars, "AAPL", TODAY) is False


def test_failed_lookup_is_unknown() -> None:
    def fail(_: str) -> list[PriceBar]:
        raise MarketDataError("down")

    assert _is_delisted(fail, "AAPL", TODAY) is None
