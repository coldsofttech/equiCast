"""The registry lock of the Screener refresh jobs, created on first use."""

from __future__ import annotations

import threading

import pytest

from equicast_api._routers._v1._market import _common as common


@pytest.fixture(autouse=True)
def _fresh_lock() -> None:
    common._syncs_lock.cache_clear()


def test_the_lock_is_made_once_and_shared() -> None:
    assert common._syncs_lock() is common._syncs_lock()


def test_a_cleared_cache_makes_a_new_lock() -> None:
    first = common._syncs_lock()
    common._syncs_lock.cache_clear()
    assert common._syncs_lock() is not first


def test_the_lock_excludes_while_held() -> None:
    lock = common._syncs_lock()
    assert isinstance(lock, type(threading.Lock()))
    with lock:
        assert lock.acquire(blocking=False) is False
    assert lock.acquire(blocking=False) is True
    lock.release()


def test_no_refresh_jobs_are_listed_before_one_is_made() -> None:
    common._SYNCS.clear()
    assert common.running_syncs() == []
