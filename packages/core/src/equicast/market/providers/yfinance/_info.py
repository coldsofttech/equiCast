"""One ``info`` request per symbol, shared by the instrument and the profile."""

from __future__ import annotations

import threading
from typing import Any

_TTL_SECONDS = 120
_MAX_ENTRIES = 256
_guard = threading.Lock()
_kept: dict[str, tuple[float, dict[str, Any]]] = {}
_locks: dict[str, threading.Lock] = {}


def _load_info(symbol: str) -> dict[str, Any]:
    """Return Yahoo Finance's ``info`` for a symbol, asking again only after a short while.

    The instrument and the profile both read it, so the second one finds it kept. Threads asking
    for the same symbol wait for the first one rather than each making the request.
    """
    import time

    import yfinance  # type: ignore[import-untyped]

    with _guard:
        lock = _locks.setdefault(symbol, threading.Lock())
    with lock:
        with _guard:
            hit = _kept.get(symbol)
        if hit is not None and time.monotonic() - hit[0] < _TTL_SECONDS:
            return hit[1]
        try:
            info: dict[str, Any] = yfinance.Ticker(symbol).info or {}
        except BaseException:
            with _guard:
                _prune()  # a symbol that fails is never kept, so its lock must not pile up
            raise
        with _guard:
            _kept[symbol] = (time.monotonic(), info)
            _prune()
        return info


def _prune() -> None:
    """Drop the oldest kept entries beyond the limit; the caller holds the guard."""
    for symbol in sorted(_kept, key=lambda s: _kept[s][0])[: max(0, len(_kept) - _MAX_ENTRIES)]:
        del _kept[symbol]
        if (lock := _locks.get(symbol)) is not None and not lock.locked():
            del _locks[symbol]
    if len(_locks) > _MAX_ENTRIES:
        for symbol in [s for s, lock in _locks.items() if s not in _kept and not lock.locked()]:
            del _locks[symbol]


def _clear_info() -> None:
    """Forget every kept ``info``."""
    with _guard:
        _kept.clear()
        _locks.clear()
