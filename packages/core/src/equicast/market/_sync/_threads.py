"""The sync's threads setting, kept in the market database."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._store import _MarketStore


def _max_threads() -> int:
    import os

    return os.cpu_count() or 1


class _Threads:
    _store: _MarketStore
    _initial_minutes: Callable[[], int | None]

    @property
    def threads(self) -> int:
        """How many fetches run at once; 0 means one after another."""
        from equicast.market._sync._settings import _settings

        stored = self._store._meta("threads")
        return min(int(stored) if stored else _settings()["default_threads"], _max_threads())

    def set_threads(self, count: int) -> None:
        """Set how many fetches run at once.

        Raises:
            InvalidThreadsError: If ``count`` is below 0 or above the number of processors.
        """
        from equicast.errors import InvalidThreadsError

        if count < 0 or count > _max_threads():
            raise InvalidThreadsError(f"threads must be between 0 and {_max_threads()}")
        self._store._set_meta("threads", str(count))

    @property
    def refresh_minutes(self) -> int:
        """How often latest prices are fetched again, shared by every user.

        The first time it is read it starts from the shortest interval any user had chosen, or the
        default, and that value is then kept.
        """
        from equicast.market._sync._settings import _settings

        stored = self._store._meta("refresh_minutes")
        if stored:
            return int(stored)
        limits = _settings()
        start = self._initial_minutes() or limits["price_fresh_minutes"]
        minutes = max(limits["min_refresh_minutes"], min(start, limits["max_refresh_minutes"]))
        self._store._set_meta("refresh_minutes", str(minutes))
        return int(minutes)

    def set_refresh_minutes(self, minutes: int) -> None:
        """Set how often latest prices are fetched again.

        Raises:
            InvalidRefreshIntervalError: If ``minutes`` is outside the allowed range.
        """
        from equicast.errors import InvalidRefreshIntervalError
        from equicast.market._sync._settings import _settings

        low, high = _settings()["min_refresh_minutes"], _settings()["max_refresh_minutes"]
        if not low <= minutes <= high:
            raise InvalidRefreshIntervalError(f"the interval must be {low} to {high} minutes")
        from datetime import UTC, datetime, timedelta

        self._store._set_meta("refresh_minutes", str(minutes))
        latest = datetime.now(UTC) + timedelta(minutes=minutes)
        self._store._cap_due("price", latest.isoformat(timespec="seconds"))
