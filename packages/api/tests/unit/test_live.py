import logging
import threading
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import pytest
from equicast_market import Quote

from equicast_api.config import IDLE_SECONDS, TICK_SECONDS
from equicast_api.config import settings as config_settings
from equicast_api.live import LiveQuotes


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


# --- watching -----------------------------------------------------------------------------------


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


# --- refreshing ---------------------------------------------------------------------------------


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
    with caplog.at_level(logging.WARNING, logger="equicast_api.live"):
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


# --- forgetting ---------------------------------------------------------------------------------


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


# --- stopping -----------------------------------------------------------------------------------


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
