"""The bulk calls the Screener uses to fill itself: snapshots, websites and a year of prices."""

from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import PriceBar, Snapshot

from .world import World


def test_snapshots_for_many_symbols_in_one_request(market: Any, world: World) -> None:
    snapshots = market.snapshots(["AAPL", "VTI", "SAP.DE"])
    assert [s.symbol for s in snapshots] == ["AAPL", "VTI", "SAP.DE"]
    assert all(isinstance(s, Snapshot) for s in snapshots)
    assert world.count("quotes") == 1


def test_a_snapshot_carries_the_figures_the_screener_shows(market: Any) -> None:
    [apple] = market.snapshots(["AAPL"])
    assert apple.name == "Apple Inc."
    assert apple.exchange == "NMS"
    assert apple.currency == "USD"
    assert apple.price == 129.0
    assert apple.change_percent == 1.5
    assert apple.market_cap == 3.0e12
    assert apple.sector == "Technology"


def test_unknown_symbols_are_left_out_of_the_snapshots(market: Any) -> None:
    assert [s.symbol for s in market.snapshots(["AAPL", "NOPE"])] == ["AAPL"]


def test_snapshots_are_never_cached(market: Any, world: World) -> None:
    market.snapshots(["AAPL"])
    market.snapshots(["AAPL"])
    assert world.count("quotes") == 2


@pytest.mark.parametrize(
    ("symbol", "website"),
    [
        ("AAPL", "https://www.apple.com"),
        ("SAP.DE", "https://www.sap.com"),
        ("VTI", "https://www.vanguard.com"),
        ("^FTSE", ""),
        ("NOPE", ""),
    ],
)
def test_website(market: Any, symbol: str, website: str) -> None:
    assert market.website(symbol) == website


def test_websites_are_never_cached(market: Any, world: World) -> None:
    market.website("AAPL")
    market.website("AAPL")
    assert world.count("summary", "AAPL") == 2


def test_recent_history_is_daily_bars_oldest_first(market: Any, world: World) -> None:
    bars = market.recent_history("AAPL")
    assert len(bars) == len(world.tickers["AAPL"]["daily"])
    assert all(isinstance(bar, PriceBar) for bar in bars)
    assert [bar.day for bar in bars] == sorted(bar.day for bar in bars)
    assert bars[-1].close == 100.0 + len(bars) - 1


def test_recent_history_of_an_unknown_symbol_is_empty(market: Any) -> None:
    assert market.recent_history("NOPE") == []


def test_recent_history_is_never_cached(market: Any, world: World) -> None:
    market.recent_history("AAPL")
    market.recent_history("AAPL")
    assert world.count("chart", "AAPL") == 2


def test_the_bulk_calls_are_not_throttled(market: Any, world: World, clock: Any) -> None:
    for symbol in ("AAPL", "VTI", "SAP.DE"):
        market.website(symbol)
        market.recent_history(symbol)
    assert clock.sleeps == []


def test_a_bulk_failure_is_retried_and_then_reported(market: Any, world: World) -> None:
    calls = {"n": 0}
    original = world.raw_json

    def flaky(url: str, params: dict[str, Any]) -> Any:
        calls["n"] += 1
        if calls["n"] <= 1:
            raise OSError("reset")
        return original(url, params)

    world.raw_json = flaky  # type: ignore[method-assign]
    assert market.website("AAPL") == "https://www.apple.com"
    assert calls["n"] == 2

    def down(url: str, params: dict[str, Any]) -> Any:
        raise OSError("down")

    world.raw_json = down  # type: ignore[method-assign]
    with pytest.raises(MarketDataError):
        market.website("AAPL")
