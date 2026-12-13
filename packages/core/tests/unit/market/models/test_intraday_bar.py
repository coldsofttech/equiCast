import dataclasses
from datetime import datetime

import pytest

from equicast.market._models import IntradayBar


def test_intraday_bar_holds_ohlcv() -> None:
    when = datetime(2026, 3, 1, 15)
    bar = IntradayBar(when, 1.0, 3.0, 0.5, 2.0, 100.0)
    assert bar.time == when
    assert (bar.open, bar.high, bar.low, bar.close, bar.volume) == (1.0, 3.0, 0.5, 2.0, 100.0)


def test_intraday_bar_is_immutable() -> None:
    bar = IntradayBar(datetime(2026, 3, 1, 15), 1, 1, 1, 1, 1)
    with pytest.raises(dataclasses.FrozenInstanceError):
        bar.close = 5.0  # type: ignore[misc]
