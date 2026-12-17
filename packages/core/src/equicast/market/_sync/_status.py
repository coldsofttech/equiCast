"""What the sync reports about itself."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MarketSyncStatus:
    """The state of the market data sync.

    ``state`` is ``"idle"``, ``"running"`` or ``"failed"``. ``done`` and ``total`` count the
    symbol datasets of the current (or last) run, and ``pending`` how many are due now.
    """

    state: str
    done: int
    total: int
    pending: int
    last_completed: str | None
    error: str | None
    rate_limited: bool
    threads: int
    max_threads: int
    refresh_minutes: int = 5
