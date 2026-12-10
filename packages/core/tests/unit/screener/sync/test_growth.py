from datetime import date, timedelta
from pathlib import Path

from equicast.market import PriceBar
from equicast.screener import ScreenerStore, ScreenerSync


def _bar(day: date, close: float) -> PriceBar:
    return PriceBar(day, close, close, close, close, 0)


def test_a_refresh_works_out_growth_and_volatility_by_default(tmp_path: Path) -> None:
    sync = ScreenerSync(ScreenerStore(tmp_path / "screener.db"), lambda symbols: [])
    start = date(2025, 1, 1)
    bars = [_bar(start + timedelta(days=i), 100.0 + i + i % 2) for i in range(400)]

    rate, volatility = sync._growth(bars, 1)

    assert rate is not None
    assert rate > 0
    assert volatility is not None
    assert volatility > 0
