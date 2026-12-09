import threading

import pytest

from equicast.screener._sync._fetching import _fetch_each


def test_without_workers_items_are_fetched_in_order() -> None:
    assert list(_fetch_each(lambda n: n * 2, [3, 1, 2], 0)) == [(3, 6), (1, 2), (2, 4)]


def test_without_items_nothing_is_fetched() -> None:
    assert list(_fetch_each(lambda n: n, [], 0)) == []
    assert list(_fetch_each(lambda n: n, [], 2)) == []


def test_with_workers_every_item_comes_back() -> None:
    assert set(_fetch_each(lambda n: n * 2, [1, 2, 3, 4], 2)) == {(1, 2), (2, 4), (3, 6), (4, 8)}


def test_with_workers_the_work_runs_off_the_calling_thread() -> None:
    names = {name for _, name in _fetch_each(lambda _: threading.current_thread().name, [1, 2], 2)}

    assert all(name.startswith("screener-fetch") for name in names)


def test_without_workers_the_work_runs_on_the_calling_thread() -> None:
    names = {name for _, name in _fetch_each(lambda _: threading.current_thread().name, [1], 0)}

    assert names == {threading.current_thread().name}


def test_a_failure_in_the_work_reaches_the_caller() -> None:
    def work(n: int) -> int:
        if n == 2:
            raise ValueError("boom")
        return n

    with pytest.raises(ValueError, match="boom"):
        list(_fetch_each(work, [1, 2], 0))
    with pytest.raises(ValueError, match="boom"):
        list(_fetch_each(work, [2], 2))


def test_closing_the_iterator_leaves_the_rest_unfetched() -> None:
    fetched: list[int] = []

    def work(n: int) -> int:
        fetched.append(n)
        return n

    results = _fetch_each(work, [1, 2, 3], 0)
    assert next(results) == (1, 1)
    results.close()

    assert fetched == [1]
