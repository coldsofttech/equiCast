"""Looking up what the account does not know about the tickers an import adds."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from equicast.imports._types import PlannedPosition

_STAGE = "saving"


def _details_of(
    positions: Sequence[PlannedPosition],
    describe: Callable[[str], tuple[str, str, str, str] | None] | None,
    progress: Callable[[str, int, int], None] | None,
) -> dict[str, tuple[str, str, str, str]]:
    """Return ``(name, exchange, type, website)`` by ticker for the positions that are new.

    A ticker ``describe`` fails on or does not know is left out. ``progress("saving", done,
    total)`` is told after each lookup, and once at the start so the total is known.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    from equicast.imports._isin_lookup import _LOOKUP_WORKERS

    wanted = [p for p in positions if not p.existing and describe is not None]
    if progress is not None:
        progress(_STAGE, 0, len(wanted))
    details: dict[str, tuple[str, str, str, str]] = {}
    if describe is None or not wanted:
        return details
    ask = describe
    with ThreadPoolExecutor(max_workers=min(_LOOKUP_WORKERS, len(wanted))) as pool:
        futures = {pool.submit(_ask, ask, position.ticker): position for position in wanted}
        for done, future in enumerate(as_completed(futures), start=1):
            found = future.result()
            if found:
                details[futures[future].ticker.upper()] = found
            if progress is not None:
                progress(_STAGE, done, len(wanted))
    return details


def _ask(
    describe: Callable[[str], tuple[str, str, str, str] | None], ticker: str
) -> tuple[str, str, str, str] | None:
    """Return what ``describe`` finds for a ticker, or nothing if it fails."""
    try:
        return describe(ticker)
    except Exception:  # a failed lookup must never fail the import
        from equicast._logs import _logger

        _logger.debug("could not look up an instrument's details", exc_info=True)
        return None
