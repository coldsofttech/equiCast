"""The lock that guards the running import previews, created on first use."""

from __future__ import annotations

import threading

import pytest

from equicast_api._routers._v1._users._accounts._imports import _progress


@pytest.fixture(autouse=True)
def _fresh_lock() -> None:
    _progress._lock.cache_clear()
    _progress._runs.clear()


def test_the_lock_is_made_once_and_shared() -> None:
    assert _progress._lock() is _progress._lock()
    assert isinstance(_progress._lock(), type(threading.Lock()))


def test_reporting_and_forgetting_work_while_the_lock_is_free() -> None:
    _progress._reporter(1, "run")("rates", 1, 2)
    assert _progress._runs == {(1, "run"): ("rates", 1, 2)}
    _progress._forget(1, "run")
    assert _progress._runs == {}


def test_the_oldest_runs_are_dropped_past_the_limit() -> None:
    for number in range(_progress._MAX_RUNS + 5):
        _progress._reporter(1, f"run-{number}")("rates", 0, 0)
    assert len(_progress._runs) == _progress._MAX_RUNS
    assert (1, "run-0") not in _progress._runs
