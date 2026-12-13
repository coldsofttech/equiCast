"""Helpers shared by the events tests."""

from typing import Any

import pytest

pd = pytest.importorskip("pandas")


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
