"""Fetching many things from the vendor, one after another or on several threads."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable, Generator


_T = TypeVar("_T")
_R = TypeVar("_R")


def _fetch_each(
    work: Callable[[_T], _R], items: list[_T], workers: int
) -> Generator[tuple[_T, _R]]:
    """Yield each item with the result of ``work`` on it, as each one finishes.

    With ``workers`` at 0 the items are fetched one after another, in order. Otherwise that
    many run at once and the results come back in the order they finish. Only the caller
    saves anything, so the store is never written from two threads at once. Closing the
    iterator drops the items not yet started and waits for the ones in flight.
    """
    if workers == 0:
        for item in items:
            yield item, work(item)
        return
    from concurrent.futures import ThreadPoolExecutor, as_completed

    pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="screener-fetch")
    try:
        futures = {pool.submit(work, item): item for item in items}
        for future in as_completed(futures):
            yield futures[future], future.result()
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
