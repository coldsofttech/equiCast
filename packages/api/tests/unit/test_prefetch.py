"""The background history downloader."""

import threading

from equicast_api._prefetch import HistoryPrefetch


def _run(prefetch: HistoryPrefetch, scope: str, symbols: list[str]) -> tuple[int, list[str]]:
    got: list[str] = []
    lock = threading.Lock()

    def fetch(symbol: str) -> None:
        with lock:
            got.append(symbol)

    added = prefetch.request(scope, symbols, fetch)
    prefetch.join()
    return added, sorted(got)


def test_each_symbol_is_fetched_once_however_it_is_spelled() -> None:
    assert _run(HistoryPrefetch(4, 60), "u", ["AAPL", "aapl", "KO"]) == (2, ["AAPL", "KO"])


def test_a_symbol_fetched_lately_is_not_fetched_again() -> None:
    prefetch = HistoryPrefetch(2, 60)
    _run(prefetch, "u", ["AAPL"])
    assert _run(prefetch, "u", ["AAPL", "KO"]) == (1, ["KO"])


def test_a_symbol_is_fetched_again_after_the_recheck_time() -> None:
    prefetch = HistoryPrefetch(2, 0)
    _run(prefetch, "u", ["AAPL"])
    assert _run(prefetch, "u", ["AAPL"]) == (1, ["AAPL"])


def test_users_are_kept_apart() -> None:
    prefetch = HistoryPrefetch(2, 60)
    _run(prefetch, "one", ["AAPL"])
    assert _run(prefetch, "two", ["AAPL"]) == (1, ["AAPL"])


def test_a_failing_fetch_does_not_stop_the_rest() -> None:
    got: list[str] = []

    def fetch(symbol: str) -> None:
        if symbol == "BAD":
            raise RuntimeError(symbol)
        got.append(symbol)

    prefetch = HistoryPrefetch(1, 60)
    assert prefetch.request("u", ["BAD", "KO"], fetch) == 2
    prefetch.join()
    assert got == ["KO"]
