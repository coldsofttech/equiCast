from datetime import date

from equicast.market._models import PriceBar


def test_price_bar_holds_ohlcv() -> None:
    bar = PriceBar(date(2026, 3, 1), 1.0, 3.0, 0.5, 2.0, 1000.0)
    assert (bar.day, bar.open, bar.high, bar.low, bar.close, bar.volume) == (
        date(2026, 3, 1),
        1.0,
        3.0,
        0.5,
        2.0,
        1000.0,
    )
