"""When the data refreshes on its own, and how many requests run at once."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast_screener._store import ScreenerStore

_MODE_KEY = "refresh_mode"
_THREADS_KEY = "threads"
_COMPLETED_KEY = "last_completed"


class _Schedule:
    """The refresh mode, the thread count and when a refresh last finished, kept in the store."""

    def __init__(
        self, store: ScreenerStore, clock: Callable[[], float], has_lookups: bool = False
    ) -> None:
        self._store = store
        self._clock = clock
        self._has_lookups = has_lookups

    @property
    def refresh_mode(self) -> str:
        """Return when the data refreshes on its own: ``daily``, ``weekly`` or ``manual``."""
        from equicast_screener._sync._settings import DEFAULT_MODE, REFRESH_MODES

        stored = self._store._get_meta(_MODE_KEY)
        return stored if stored in REFRESH_MODES else DEFAULT_MODE

    def set_refresh_mode(self, mode: str) -> None:
        """Choose when the data refreshes on its own.

        Raises:
            InvalidRefreshModeError: If the mode is not one of ``daily``, ``weekly`` or ``manual``.
        """
        from equicast_screener._errors import InvalidRefreshModeError
        from equicast_screener._sync._settings import REFRESH_MODES

        if mode not in REFRESH_MODES:
            modes = ", ".join(REFRESH_MODES)
            raise InvalidRefreshModeError(f"refresh mode must be one of: {modes}")
        self._store._set_meta(_MODE_KEY, mode)

    @property
    def threads(self) -> int:
        """Return how many requests to the vendor run at once; 0 is one after another."""
        from equicast_screener._sync._helpers import _max_threads
        from equicast_screener._sync._settings import DEFAULT_THREADS

        stored = self._store._get_meta(_THREADS_KEY)
        value = int(stored) if stored is not None and stored.isdigit() else DEFAULT_THREADS
        return min(value, _max_threads())

    def set_threads(self, count: int) -> None:
        """Choose how many requests to the vendor run at once.

        Raises:
            InvalidThreadsError: If the count is below 0 or above the number of processors.
        """
        from equicast_screener._errors import InvalidThreadsError
        from equicast_screener._sync._helpers import _max_threads

        if not 0 <= count <= _max_threads():
            raise InvalidThreadsError(f"threads must be between 0 and {_max_threads()}")
        self._store._set_meta(_THREADS_KEY, str(count))

    def last_completed(self) -> float | None:
        """Return when a refresh last finished, or ``None`` if none has."""
        stored = self._store._get_meta(_COMPLETED_KEY)
        return float(stored) if stored else None

    def mark_completed(self) -> None:
        """Note that a refresh just finished."""
        self._store._set_meta(_COMPLETED_KEY, str(self._clock()))

    def is_due(self) -> bool:
        """Return whether a refresh should run now, given the refresh mode and the last one."""
        from datetime import datetime

        from equicast_screener._sync._settings import _DAY, MODE_DAYS

        mode = self.refresh_mode
        last = self.last_completed()
        if mode == "manual":
            return False
        if last is None or (self._has_lookups and self._store._has_pending_lookups()):
            return True
        now = self._clock()
        if mode == "daily":
            return datetime.fromtimestamp(last).date() < datetime.fromtimestamp(now).date()
        return bool(now - last >= MODE_DAYS[mode] * _DAY)
