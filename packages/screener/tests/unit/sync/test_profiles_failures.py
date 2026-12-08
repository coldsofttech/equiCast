import threading

import pytest
from equicast_market import MarketDataError

from equicast_screener import ScreenerStore
from equicast_screener._sync._pause import _RateLimitPause
from equicast_screener._sync._profiles import _look_up_details
from equicast_screener._sync._settings import MAX_LOOKUP_FAILURES

from ._profiles_support import Recorder, _row, _run
from .conftest import Clock, stock


def test_a_stopped_refresh_ends_the_step_unfinished(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL")
    stop = threading.Event()
    stop.set()

    assert _run(store, clock, Recorder(), website=lambda s: "x", stop=stop) is False
    assert _row(store, "AAPL").website == ""


def test_a_failed_lookup_is_skipped_and_the_rest_carry_on(
    store: ScreenerStore, clock: Clock
) -> None:
    stock(store, "AAPL", "MSFT")
    recorder = Recorder()

    def website(symbol: str) -> str:
        if symbol == "AAPL":
            raise MarketDataError("offline")
        return "https://m.example"

    finished = _run(store, clock, recorder, website=website)

    assert finished is True
    assert _row(store, "AAPL").website == ""
    assert _row(store, "MSFT").website == "https://m.example"
    assert recorder.advanced == 2


def test_the_step_ends_early_after_too_many_failures_in_a_row(
    store: ScreenerStore, clock: Clock
) -> None:
    symbols = [f"S{n:03d}" for n in range(MAX_LOOKUP_FAILURES + 5)]
    stock(store, *symbols)
    calls: list[str] = []

    def website(symbol: str) -> str:
        calls.append(symbol)
        raise MarketDataError("offline")

    finished = _run(store, clock, Recorder(), website=website)

    assert finished is True
    assert len(calls) == MAX_LOOKUP_FAILURES


def test_a_success_ends_the_run_of_failures(store: ScreenerStore, clock: Clock) -> None:
    symbols = [f"S{n:03d}" for n in range(MAX_LOOKUP_FAILURES + 5)]
    stock(store, *symbols)
    calls: list[str] = []

    def website(symbol: str) -> str:
        calls.append(symbol)
        if len(calls) % 2 == 0:
            return "https://ok.example"
        raise MarketDataError("flaky")

    _run(store, clock, Recorder(), website=website)

    assert len(calls) == len(symbols)


@pytest.mark.parametrize("workers", [0, 2])
def test_lookups_can_run_on_several_threads(
    store: ScreenerStore, clock: Clock, workers: int
) -> None:
    stock(store, "AAPL", "MSFT", "NVDA")
    stop = threading.Event()

    finished = _look_up_details(
        store=store,
        website=lambda symbol: f"https://{symbol.lower()}.example",
        history=None,
        clock=clock,
        stop=stop,
        pause=_RateLimitPause(stop, clock),
        workers=workers,
        begin=lambda total, done: None,
        advance=lambda: None,
    )

    assert finished is True
    assert {_row(store, s).website for s in ("AAPL", "MSFT", "NVDA")} == {
        "https://aapl.example",
        "https://msft.example",
        "https://nvda.example",
    }
