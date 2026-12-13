"""Where a refresh stands."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SyncStatus:
    """Where the refresh of the Screener's data stands."""

    state: str  # "idle", "running" or "failed"
    done: int
    total: int
    last_completed: float | None
    refresh_mode: str
    ready: int
    error: str = ""
    rate_limited: bool = False  # the refresh failed because the vendor limited the requests
    resume_in: int = 0  # seconds left of a pause to stay under the vendor's limit; 0 if none
    # While running: "prices", then "profiles" (websites and one-year growth); "waiting" while the
    # vendor limits the requests and the refresh is about to try again.
    phase: str = "prices"
    threads: int = 0  # requests to the vendor at once; 0 is one after another
    max_threads: int = 1  # the most ``threads`` can be
    growth: int = 0  # securities that have their one-year growth looked up
