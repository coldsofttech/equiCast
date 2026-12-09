"""Fetching watched quotes on their interval."""

import logging
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from equicast.market import Quote

from equicast_api._config import _settings as config_settings
from equicast_api._live import LiveQuotes

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator


@pytest.fixture(autouse=True)
def _fast_ticks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_settings, "TICK_SECONDS", 0.01)


class Fetcher:
    """A fetch function that records its calls and can be told what to return or raise."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.result: Quote | None = Quote(10.0, 9.0, "USD")
        self.error: Exception | None = None
        self.called = threading.Event()

    def __call__(self, provider: str, symbol: str) -> Quote | None:
        self.calls.append((provider, symbol))
        self.called.set()
        if self.error is not None:
            raise self.error
        return self.result


@pytest.fixture
def fetcher() -> Fetcher:
    return Fetcher()


@pytest.fixture
def quotes(fetcher: Fetcher) -> Iterator[LiveQuotes]:
    watcher = LiveQuotes(fetcher)
    yield watcher
    watcher.stop()
    if watcher._thread is not None:
        watcher._thread.join(2)


def wait_until(condition: Callable[[], bool], timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return condition()


def test_a_new_watch_is_fetched_at_once_and_the_quote_is_stored(
    quotes: LiveQuotes, fetcher: Fetcher
) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert wait_until(lambda: quotes.watch("yahoo_finance", "AAPL", 5)[0] is not None)
    quote, updated = quotes.watch("yahoo_finance", "AAPL", 5)
    assert quote == Quote(10.0, 9.0, "USD")
    assert updated is not None
    assert updated.tzinfo is UTC
    assert abs(datetime.now(UTC) - updated) < timedelta(seconds=30)
    assert fetcher.calls[0] == ("yahoo_finance", "aapl")


def test_the_fetch_gets_the_provider_and_the_folded_symbol(
    quotes: LiveQuotes, fetcher: Fetcher
) -> None:
    quotes.watch("yahoo_finance", " Brk.B ", 5)
    assert fetcher.called.wait(5)
    assert fetcher.calls[0] == ("yahoo_finance", "brk.b")


def test_a_watch_is_not_fetched_again_before_its_interval(
    quotes: LiveQuotes, fetcher: Fetcher
) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert fetcher.called.wait(5)
    time.sleep(0.2)
    assert len(fetcher.calls) == 1


def test_a_watch_is_fetched_again_once_it_is_due(quotes: LiveQuotes, fetcher: Fetcher) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert fetcher.called.wait(5)
    quotes._watches[("yahoo_finance", "aapl")].due = 0.0
    assert wait_until(lambda: len(fetcher.calls) >= 2)


def test_the_next_refresh_is_scheduled_one_interval_ahead(
    quotes: LiveQuotes, fetcher: Fetcher
) -> None:
    quotes.watch("yahoo_finance", "AAPL", 2)
    assert fetcher.called.wait(5)
    assert wait_until(
        lambda: quotes._watches[("yahoo_finance", "aapl")].due > time.monotonic() + 60
    )
    assert quotes._watches[("yahoo_finance", "aapl")].due <= time.monotonic() + 120


def test_a_quote_the_vendor_does_not_have_leaves_the_old_one(
    quotes: LiveQuotes, fetcher: Fetcher
) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert wait_until(lambda: quotes.watch("yahoo_finance", "AAPL", 5)[0] is not None)
    fetcher.result = None
    quotes._watches[("yahoo_finance", "aapl")].due = 0.0
    assert wait_until(lambda: len(fetcher.calls) >= 2)
    time.sleep(0.05)
    assert quotes.watch("yahoo_finance", "AAPL", 5)[0] == Quote(10.0, 9.0, "USD")


def test_a_new_quote_replaces_the_old_one(quotes: LiveQuotes, fetcher: Fetcher) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert wait_until(lambda: quotes.watch("yahoo_finance", "AAPL", 5)[0] is not None)
    fetcher.result = Quote(11.0)
    quotes._watches[("yahoo_finance", "aapl")].due = 0.0
    assert wait_until(lambda: quotes.watch("yahoo_finance", "AAPL", 5)[0] == Quote(11.0))


def test_a_failing_fetch_is_logged_and_the_thread_goes_on(
    quotes: LiveQuotes, fetcher: Fetcher, caplog: pytest.LogCaptureFixture
) -> None:
    fetcher.error = OSError("vendor down")
    with caplog.at_level(logging.WARNING, logger="equicast_api._live"):
        quotes.watch("yahoo_finance", "AAPL", 5)
        assert fetcher.called.wait(5)
        assert wait_until(lambda: "live quote refresh failed" in caplog.text)
    assert quotes.watch("yahoo_finance", "AAPL", 5)[0] is None
    assert quotes._thread is not None
    assert quotes._thread.is_alive()
    fetcher.error = None
    quotes._watches[("yahoo_finance", "aapl")].due = 0.0
    assert wait_until(lambda: quotes.watch("yahoo_finance", "AAPL", 5)[0] is not None)


def test_a_failing_watch_does_not_stop_the_others(quotes: LiveQuotes) -> None:
    def fetch(provider: str, symbol: str) -> Quote | None:
        if symbol == "bad":
            raise RuntimeError("boom")
        return Quote(1.0)

    watcher = LiveQuotes(fetch)
    try:
        watcher.watch("yahoo_finance", "bad", 5)
        watcher.watch("yahoo_finance", "good", 5)
        assert wait_until(lambda: watcher.watch("yahoo_finance", "good", 5)[0] == Quote(1.0))
    finally:
        watcher.stop()


def test_a_watch_removed_during_a_fetch_is_not_resurrected(quotes: LiveQuotes) -> None:
    started, release = threading.Event(), threading.Event()

    def slow(provider: str, symbol: str) -> Quote | None:
        started.set()
        release.wait(5)
        return Quote(1.0)

    watcher = LiveQuotes(slow)
    try:
        watcher.watch("yahoo_finance", "AAPL", 5)
        assert started.wait(5)
        with watcher._lock:
            del watcher._watches[("yahoo_finance", "aapl")]
        release.set()
        time.sleep(0.1)
        assert watcher._watches == {}
    finally:
        release.set()
        watcher.stop()
