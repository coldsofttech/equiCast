"""The pandas frames the fake market serves."""

from typing import Any

import pytest

pd = pytest.importorskip("pandas")


ZONE = "America/New_York"


def _daily(days: int = 30, start_price: float = 100.0) -> Any:
    index = pd.date_range(end=pd.Timestamp.now(tz=ZONE).normalize(), periods=days, freq="B")
    close = [start_price + i for i in range(len(index))]
    return pd.DataFrame(
        {
            "Open": [c - 1 for c in close],
            "High": [c + 2 for c in close],
            "Low": [c - 2 for c in close],
            "Close": close,
            "Volume": [1000.0 + i for i in range(len(index))],
        },
        index=index,
    )


def _hourly() -> Any:
    day = pd.Timestamp.now(tz=ZONE).normalize() - pd.Timedelta(days=1)
    index = pd.DatetimeIndex([day + pd.Timedelta(hours=h) for h in range(9, 16)])
    close = [200.0 + i for i in range(len(index))]
    return pd.DataFrame(
        {
            "Open": close,
            "High": [c + 1 for c in close],
            "Low": [c - 1 for c in close],
            "Close": close,
            "Volume": [500.0] * len(index),
        },
        index=index,
    )


def _dividends() -> Any:
    now = pd.Timestamp.now(tz=ZONE)
    index = pd.DatetimeIndex([now - pd.Timedelta(days=d) for d in (20, 110, 200, 600)])
    return pd.Series([0.25, 0.25, 0.24, 0.22], index=index).sort_index()
