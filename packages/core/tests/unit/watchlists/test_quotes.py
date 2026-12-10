from __future__ import annotations

import pytest

from equicast.market import Snapshot
from equicast.screener import ScreenerRow
from equicast.watchlists import watchlist_quotes


def _row(trend: tuple[float, ...]) -> ScreenerRow:
    return ScreenerRow(
        "VOD.L", "Vodafone", "EQUITY", "LSE", "gb", "GBp", None, None, None, None, None, trend=trend
    )


def test_prices_are_converted_and_changes_come_from_the_chart() -> None:
    asked: list[str] = []

    def rate_of(symbol: str) -> tuple[float, str]:
        asked.append(symbol)
        return 1.25, "USD"

    (quote,) = watchlist_quotes(
        ["VOD.L"],
        snapshots=lambda symbols: [
            Snapshot(symbol="VOD.L", currency="GBp", price=200.0, market_cap=1000.0)
        ],
        rows={"VOD.L": _row((100.0, 160.0))},
        rate_of=rate_of,
        currency="USD",
        added={"VOD.L": (1.0, "GBP")},
    )
    assert quote.since_added_pct == pytest.approx(100.0)
    assert asked == ["GBPUSD=X"]
    assert quote.price == pytest.approx(2.5)
    assert quote.base_currency == "GBP"
    assert quote.base_price == pytest.approx(2.0)
    assert quote.market_cap == pytest.approx(1250.0)
    assert quote.change_1w_pct == pytest.approx(100.0)
    assert quote.change_1y_pct is None
    assert quote.week52_low == pytest.approx(1.25)


def test_an_unknown_symbol_has_no_figures() -> None:
    (quote,) = watchlist_quotes(
        ["NOPE"], snapshots=lambda symbols: [], rows={}, rate_of=lambda s: None, currency="GBP"
    )
    assert (quote.price, quote.history_pending) == (None, True)
