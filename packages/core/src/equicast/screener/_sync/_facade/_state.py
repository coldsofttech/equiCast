"""What a refresh knows about itself."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from equicast.market import FundFacts, PriceBar, Snapshot
    from equicast.screener._models import Listing, Scope
    from equicast.screener._store import ScreenerStore


class _State:
    """What a refresh knows about itself."""

    def __init__(
        self,
        store: ScreenerStore,
        snapshots: Callable[[list[str]], list[Snapshot]],
        listings: Callable[[], Iterable[Listing]] | None = None,
        clock: Callable[[], float] | None = None,
        website: Callable[[str], str] | None = None,
        history: Callable[[str, int], list[PriceBar]] | None = None,
        scope: Callable[[], Scope] | None = None,
        fund_facts: Callable[[str], FundFacts] | None = None,
        growth: Callable[[list[PriceBar], int], tuple[float | None, float | None]] | None = None,
    ) -> None:
        import threading
        import time

        from equicast.screener._sync._growth import _growth_and_volatility
        from equicast.screener._sync._helpers import _all_listings
        from equicast.screener._sync._pause import _RateLimitPause
        from equicast.screener._sync._schedule import _Schedule

        clock = clock or time.time
        self._store = store
        self._snapshots = snapshots
        self._website = website
        self._history = history
        self._fund_facts = fund_facts
        self._growth = growth or _growth_and_volatility
        self._scope = scope
        self._listings = listings or _all_listings
        self._clock = clock
        self._lock = threading.Lock()
        self._looking: set[str] = set()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._stopping = False
        self._generation = 0
        self._pause = _RateLimitPause(self._stop, clock)
        self._schedule = _Schedule(
            store,
            clock,
            has_lookups=website is not None or history is not None or fund_facts is not None,
        )
        self._state = "idle"
        self._done = 0
        self._total = 0
        self._error = ""
        self._limited = False
        self._phase = "prices"
        self._lookups_began: tuple[float, int] | None = None

    def _halted(self) -> bool:
        """Return whether the refresh must end: it was stopped or its file was deleted."""
        if self._stop.is_set():
            return True
        if self._file_recreated():
            # Wake the lookup threads too, so none carries on with data for the old file.
            self._stop.set()
            return True
        return False

    def _file_recreated(self) -> bool:
        """Return whether the file was deleted since this attempt began (and nobody stopped it)."""
        self._store._ensure()
        return not self._stopping and self._store._generation != self._generation

    def _finish(self, state: str, error: str, *, limited: bool = False) -> None:
        with self._lock:
            self._state = state
            self._error = error
            self._limited = limited

    def _measured_speed(self) -> float | None:
        from equicast.screener._sync._settings import MIN_MEASURED_LOOKUPS

        with self._lock:
            began = self._lookups_began
            done = self._done
        if began is None:
            return None
        started, base = began
        looked_up, elapsed = done - base, self._clock() - started
        if looked_up < MIN_MEASURED_LOOKUPS or elapsed <= 0:
            return None
        return looked_up / elapsed

    def _remember_speed(self) -> None:
        speed = self._measured_speed()
        if speed is not None:
            self._store._set_meta("lookup_speed", f"{speed:.4f}")
        with self._lock:
            self._lookups_began = None
