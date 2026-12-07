"""Several threads sharing one provider, as the API and the Screener do."""

import threading
from typing import Any

from .conftest import World


def _run(workers: list[Any]) -> list[Exception]:
    errors: list[Exception] = []

    def guard(work: Any) -> None:
        try:
            work()
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=guard, args=(work,)) for work in workers]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return errors


def test_threads_asking_different_questions_all_get_answers(market: Any) -> None:
    answers: dict[str, Any] = {}

    def ask(name: str, call: Any) -> Any:
        return lambda: answers.__setitem__(name, call())

    errors = _run(
        [
            ask("details", lambda: market.details("AAPL")),
            ask("profile", lambda: market.profile("AAPL")),
            ask("history", lambda: market.history("VTI")),
            ask("news", lambda: market.news("AAPL")),
            ask("quote", lambda: market.quote("SAP.DE")),
            ask("snapshots", lambda: market.snapshots(["AAPL", "VTI"])),
            ask("website", lambda: market.website("AAPL")),
        ]
    )
    assert errors == []
    assert set(answers) == {
        "details",
        "profile",
        "history",
        "news",
        "quote",
        "snapshots",
        "website",
    }
    assert answers["details"].symbol == "AAPL"
    assert len(answers["snapshots"]) == 2


def test_threads_asking_the_same_question_agree(market: Any) -> None:
    answers: list[Any] = []
    errors = _run([lambda: answers.append(market.profile("AAPL")) for _ in range(12)])
    assert errors == []
    assert len(answers) == 12
    assert all(answer == answers[0] for answer in answers)


def test_yahoo_requests_never_overlap(market: Any, world: World) -> None:
    running = 0
    peak = 0
    guard = threading.Lock()
    original = world.module().Ticker
    import sys

    class Watched(original):  # type: ignore[valid-type, misc]
        @property
        def info(self) -> Any:
            nonlocal running, peak
            with guard:
                running += 1
                peak = max(peak, running)
            try:
                return super().info
            finally:
                with guard:
                    running -= 1

    sys.modules["yfinance"].Ticker = Watched  # type: ignore[attr-defined]
    errors = _run([lambda s=s: market.profile(s) for s in ("AAPL", "VTI", "SAP.DE", "^FTSE")])
    assert errors == []
    assert peak == 1


def test_bulk_calls_may_overlap_with_each_other(market: Any) -> None:
    results: list[Any] = []
    errors = _run(
        [lambda s=s: results.append(market.recent_history(s)) for s in ("AAPL", "VTI", "SAP.DE")]
    )
    assert errors == []
    assert len(results) == 3
    assert all(len(bars) > 0 for bars in results)
