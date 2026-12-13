"""Watching symbols: the thread, the interval and what a watch keeps."""

import threading
import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from equicast.market import Quote

from equicast_api._config import IDLE_SECONDS, TICK_SECONDS
from equicast_api._config import _settings as config_settings
from equicast_api._live import LiveQuotes

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator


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


@pytest.fixture(autouse=True)
def _fast_ticks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_settings, "TICK_SECONDS", 0.01)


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


def test_the_constants() -> None:
    assert IDLE_SECONDS == 15 * 60
    assert TICK_SECONDS == 5.0


def test_the_first_watch_has_no_quote_yet(quotes: LiveQuotes) -> None:
    assert quotes.watch("yahoo_finance", "AAPL", 5) == (None, None)


def test_watching_starts_a_daemon_thread(quotes: LiveQuotes) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    thread = quotes._thread
    assert thread is not None
    assert thread.is_alive()
    assert thread.daemon is True
    assert thread.name == "live-quotes"


def test_no_thread_runs_before_the_first_watch(quotes: LiveQuotes) -> None:
    assert quotes._thread is None


def test_one_thread_serves_every_watch(quotes: LiveQuotes) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    thread = quotes._thread
    quotes.watch("yahoo_finance", "MSFT", 5)
    quotes.watch("yahoo_finance", "AAPL", 10)
    assert quotes._thread is thread


def test_symbols_are_stripped_and_case_folded(quotes: LiveQuotes) -> None:
    quotes.watch("yahoo_finance", " AAPL ", 5)
    quotes.watch("yahoo_finance", "aapl", 5)
    assert list(quotes._watches) == [("yahoo_finance", "aapl")]


def test_providers_are_watched_separately(quotes: LiveQuotes) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    quotes.watch("other", "AAPL", 5)
    assert len(quotes._watches) == 2


def test_the_interval_is_in_seconds_and_follows_the_latest_request(quotes: LiveQuotes) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert quotes._watches[("yahoo_finance", "aapl")].interval == 300.0
    quotes.watch("yahoo_finance", "AAPL", 15)
    assert quotes._watches[("yahoo_finance", "aapl")].interval == 900.0


def test_watching_again_keeps_the_stored_quote_and_refreshes_last_seen() -> None:
    watcher = LiveQuotes(lambda provider, symbol: None)  # nothing is ever fetched
    try:
        watcher.watch("yahoo_finance", "AAPL", 5)
        watch = watcher._watches[("yahoo_finance", "aapl")]
        stored = Quote(1.0)
        watch.quote, watch.updated = stored, datetime(2026, 1, 1, tzinfo=UTC)
        before = watch.last_seen
        time.sleep(0.01)
        assert watcher.watch("yahoo_finance", "AAPL", 5) == (
            stored,
            datetime(2026, 1, 1, tzinfo=UTC),
        )
        assert watch.last_seen > before
    finally:
        watcher.stop()
