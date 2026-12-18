"""Keeps valued accounts for a short while, so sorting and paging by a valued column is quick."""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

from fastapi import Request  # read by FastAPI at import time, so not under TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from equicast_api._schemas._v1 import AccountResponse

# Long enough to cover a run of sort and page clicks; short enough that new prices show up soon.
_TTL_SECONDS = 30.0

_lock = threading.Lock()
_entries: dict[int, tuple[float, list[AccountResponse]]] = {}


def _cached(user_id: int, build: Callable[[], list[AccountResponse]]) -> list[AccountResponse]:
    """Return the user's valued accounts, building them only when none are kept or they are old."""
    now = time.monotonic()
    with _lock:
        entry = _entries.get(user_id)
    if entry is not None and now - entry[0] < _TTL_SECONDS:
        return entry[1]
    built = build()
    with _lock:
        _entries[user_id] = (time.monotonic(), built)
    return built


def _clear() -> None:
    """Forget every kept valuation, because something changed."""
    with _lock:
        _entries.clear()


def _clear_on_write(request: Request) -> Iterator[None]:
    """Router dependency: drop the kept valuations before and after any request that writes."""
    writes = request.method not in {"GET", "HEAD", "OPTIONS"}
    if writes:
        _clear()
    yield
    if writes:
        _clear()
