"""Forgetting idle watches, and stopping the thread."""

import threading
import time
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


def test_a_watch_nobody_asked_about_lately_is_forgotten(
    quotes: LiveQuotes, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config_settings, "IDLE_SECONDS", 0.05)
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert wait_until(lambda: quotes._watches == {})


def test_a_watch_that_keeps_being_asked_about_stays(
    quotes: LiveQuotes, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config_settings, "IDLE_SECONDS", 0.5)
    end = time.monotonic() + 0.8
    while time.monotonic() < end:
        quotes.watch("yahoo_finance", "AAPL", 5)
        time.sleep(0.02)
    assert ("yahoo_finance", "aapl") in quotes._watches


def test_a_forgotten_watch_starts_over_with_no_quote(
    quotes: LiveQuotes, monkeypatch: pytest.MonkeyPatch, fetcher: Fetcher
) -> None:
    monkeypatch.setattr(config_settings, "IDLE_SECONDS", 0.05)
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert wait_until(lambda: quotes.watch("yahoo_finance", "AAPL", 5)[0] is not None)
    assert wait_until(lambda: quotes._watches == {})
    fetcher.result = None
    assert quotes.watch("yahoo_finance", "AAPL", 5) == (None, None)


def test_stop_ends_the_thread(quotes: LiveQuotes) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    thread = quotes._thread
    assert thread is not None
    quotes.stop()
    thread.join(2)
    assert not thread.is_alive()


def test_stopping_before_any_watch_is_harmless() -> None:
    LiveQuotes(lambda provider, symbol: None).stop()


def test_watching_after_a_stop_starts_a_new_thread(quotes: LiveQuotes) -> None:
    quotes.watch("yahoo_finance", "AAPL", 5)
    first = quotes._thread
    assert first is not None
    quotes.stop()
    first.join(2)
    quotes.watch("yahoo_finance", "AAPL", 5)
    assert quotes._thread is not first
    assert quotes._thread is not None
    assert quotes._thread.is_alive()


def test_many_threads_may_watch_at_once(quotes: LiveQuotes) -> None:
    errors: list[Exception] = []

    def work(index: int) -> None:
        try:
            for _ in range(20):
                quotes.watch("yahoo_finance", f"S{index % 3}", 5)
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert set(quotes._watches) == {("yahoo_finance", f"s{i}") for i in range(3)}
