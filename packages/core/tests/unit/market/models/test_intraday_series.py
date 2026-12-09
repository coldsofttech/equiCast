import dataclasses
from datetime import datetime

import pytest

from equicast.market._models import IntradayBar, IntradaySeries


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
