"""A symbol the market cannot price is left alone for a while, longer after each miss."""

import time

import pytest
from equicast.market import Quote

from equicast_api import _live_watch
from equicast_api._live import LiveQuotes


@pytest.fixture
def live(monkeypatch: pytest.MonkeyPatch) -> LiveQuotes:
    monkeypatch.setattr(LiveQuotes, "_start", lambda self: None)
    return LiveQuotes(lambda provider, symbol: None)


def test_a_symbol_not_yet_missed_is_not_cooling(live: LiveQuotes) -> None:
    live.watch("p", "RNO.L", 5)
    assert not live.cooling("p", "RNO.L")
    assert not live.cooling("p", "unwatched")


def test_a_miss_makes_the_symbol_cool_down(live: LiveQuotes) -> None:
    live.watch("p", "RNO.L", 5)
    live.miss("p", "rno.l")
    assert live.cooling("p", "RNO.L")


def test_the_wait_doubles_and_is_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast_api import _config

    monkeypatch.setattr(_config._settings, "MISS_BASE_SECONDS", 10.0)
    monkeypatch.setattr(_config._settings, "MISS_MAX_SECONDS", 50.0)
    assert [_live_watch._delay(n) for n in (1, 2, 3, 4, 5)] == [10.0, 20.0, 40.0, 50.0, 50.0]


def test_the_symbol_is_tried_again_once_the_wait_is_over(
    live: LiveQuotes, monkeypatch: pytest.MonkeyPatch
) -> None:
    live.watch("p", "RNO.L", 5)
    live.miss("p", "RNO.L")
    now = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: now + 3600.0)
    assert not live.cooling("p", "RNO.L")


def test_a_stored_quote_ends_the_cooling(live: LiveQuotes) -> None:
    live.watch("p", "RNO.L", 5)
    live.miss("p", "RNO.L")
    live.store("p", "RNO.L", Quote(10.0, 9.0, "GBP"))
    assert not live.cooling("p", "RNO.L")


def test_a_symbol_with_a_price_keeps_it_when_a_miss_is_noted(live: LiveQuotes) -> None:
    live.watch("p", "VWRL.L", 5)
    live.store("p", "VWRL.L", Quote(10.0, 9.0, "GBP"))
    live.miss("p", "VWRL.L")
    assert not live.cooling("p", "VWRL.L")
    assert live.watch("p", "VWRL.L", 5)[0] is not None
