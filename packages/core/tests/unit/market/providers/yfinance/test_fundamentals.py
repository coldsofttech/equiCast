import types
from typing import Any

import pytest

from equicast.market.providers.yfinance._fundamentals import _dividends_last_year, _ratio

from .fundamentals_helpers import pd


def _paid(*days_ago: int, tz: str | None = "UTC") -> Any:
    now = pd.Timestamp.now(tz=tz)
    index = pd.DatetimeIndex([now - pd.Timedelta(days=d) for d in days_ago])
    return types.SimpleNamespace(dividends=pd.Series([0.5] * len(days_ago), index=index))


@pytest.mark.parametrize(
    ("numerator", "denominator", "expected"),
    [(10.0, 4.0, 2.5), (0.0, 4.0, 0.0), (-8.0, 2.0, -4.0), (1.0, 0.5, 2.0)],
)
def test_ratio_divides(numerator: float, denominator: float, expected: float) -> None:
    assert _ratio(numerator, denominator) == expected


@pytest.mark.parametrize(
    ("numerator", "denominator"), [(None, 2.0), (2.0, None), (2.0, 0.0), (None, None), (None, 0.0)]
)
def test_ratio_gives_none_without_both_figures(
    numerator: float | None, denominator: float | None
) -> None:
    assert _ratio(numerator, denominator) is None


def test_counts_only_payments_in_the_last_twelve_months() -> None:
    assert _dividends_last_year(_paid(10, 100, 200, 400, 800)) == 3


def test_counts_nothing_without_payments() -> None:
    empty = types.SimpleNamespace(
        dividends=pd.Series([], dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
    )
    assert _dividends_last_year(empty) == 0


def test_works_with_naive_timestamps() -> None:
    assert _dividends_last_year(_paid(5, 50, tz=None)) == 2


def test_a_failing_lookup_counts_zero() -> None:
    assert _dividends_last_year(types.SimpleNamespace(dividends=None)) == 0
    assert _dividends_last_year(object()) == 0


def test_the_count_is_an_int() -> None:
    assert type(_dividends_last_year(_paid(1))) is int
