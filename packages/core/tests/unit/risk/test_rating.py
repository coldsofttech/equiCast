from __future__ import annotations

from datetime import date, timedelta
from itertools import accumulate
from operator import mul

from equicast.market import PriceBar
from equicast.risk import RiskSource, rate_holding

_START = date(2020, 1, 3)
_TWENTY_FIVE_PERCENT = 0.0347  # weekly swing giving about 25% a year


def _bars(factors: list[float]) -> list[PriceBar]:
    """One bar a week, each close the one before times the next factor."""
    closes = accumulate(factors, mul, initial=100.0)
    return [
        PriceBar(_START + timedelta(weeks=week), close, close, close, close, 0.0)
        for week, close in enumerate(closes)
    ]


def _swings(size: float, weeks: int = 200) -> list[float]:
    """Factors that go up and back down by ``size``."""
    return [1 + size if week % 2 == 0 else 1 / (1 + size) for week in range(weeks)]


def test_volatility_sets_the_level() -> None:
    rating = rate_holding(_bars(_swings(_TWENTY_FIVE_PERCENT)), "EQUITY", beta=1.1)
    assert (rating.level, rating.name, rating.source) == (5, "Elevated", RiskSource.VOLATILITY)
    assert rating.volatility is not None
    assert 24 < rating.volatility < 26
    assert rating.beta == 1.1
    assert not rating.limited_data
    assert not rating.anchored


def test_money_market_with_an_outlier_week_stays_low() -> None:
    factors = [1.0] * 260
    factors[100] = 1.15
    rating = rate_holding(_bars(factors), "MONEYMARKET")
    assert (rating.level, rating.source, rating.anchored) == (2, RiskSource.ANCHOR, True)


def test_calm_share_keeps_its_minimum() -> None:
    rating = rate_holding(_bars(_swings(0.001)), "EQUITY")
    assert (rating.level, rating.anchored) == (4, True)
    assert (rating.type_label, rating.lowest_level, rating.highest_level) == (
        "Individual shares",
        4,
        7,
    )


def test_crypto_and_leveraged_funds_are_fixed() -> None:
    calm = _bars(_swings(0.001))
    for rating in (
        rate_holding(calm, "CRYPTOCURRENCY"),
        rate_holding(calm, "ETF", name="ProShares UltraPro QQQ"),
    ):
        assert (rating.level, rating.source) == (7, RiskSource.FIXED)


def test_deep_fall_raises_the_level_by_one() -> None:
    swings = _swings(_TWENTY_FIVE_PERCENT, 250)
    factors = swings[:150] + [factor * 0.991 for factor in swings[150:]]
    rating = rate_holding(_bars(factors), "EQUITY")
    assert rating.max_drawdown is not None
    assert rating.max_drawdown > 55
    assert (rating.level, rating.source) == (6, RiskSource.DRAWDOWN)


def test_short_history_gives_the_typical_level() -> None:
    rating = rate_holding(_bars(_swings(0.1, 51)), "EQUITY")
    assert (rating.level, rating.source, rating.limited_data) == (5, RiskSource.TYPICAL, True)
    assert not rate_holding(_bars(_swings(0.1, 52)), "EQUITY").limited_data


def test_not_rated() -> None:
    for rating in (rate_holding([], "CRYPTOCURRENCY"), rate_holding(_bars([1.0]), "INDEX")):
        assert (rating.level, rating.name, rating.source) == (None, "Not rated", None)


def test_unknown_type_is_measured_only() -> None:
    rating = rate_holding(_bars(_swings(0.001)), "ETF")
    assert (rating.level, rating.anchored) == (2, False)


def test_only_the_last_five_years_and_weekly_closes_count() -> None:
    bars = _bars([1.5, 1 / 1.5] * 5 + [1.0] * 300)
    midweek = [PriceBar(b.day - timedelta(days=2), 1.0, 1.0, 1.0, 1.0, 0.0) for b in bars]
    rating = rate_holding(bars + midweek, "ETF")
    assert rating.volatility == 0
    assert rating.window_end == bars[-1].day
