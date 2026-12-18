"""Pricing an account's steps from the market database, for its value history."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_api import _market_sync

if TYPE_CHECKING:
    from equicast import Valuer
    from equicast.pies import Priced, Step


def _stored_priced(
    valued: Valuer, steps: dict[str, list[Step]], interval: str | None
) -> tuple[dict[str, Priced], int]:
    """Return each symbol's stored closes and rates, and how many symbols could not be priced.

    Nothing is fetched here. A symbol with no stored price, bars or exchange rate is skipped and
    counted, and queued for the background sync, so a later request finds it.
    """
    from equicast.imports import split_currency
    from equicast.pies import Priced

    valued.warm(list(steps))
    parts: dict[str, tuple[str, float]] = {}
    for symbol in steps:
        quoted = valued.quoted_currency(symbol)
        if quoted is not None:
            parts[symbol] = split_currency(quoted)
    pairs = {
        f"{major}{valued.currency}=X" for major, _ in parts.values() if major != valued.currency
    }
    closes = _market_sync.stored_closes(list(parts), interval)
    rates = _market_sync.stored_closes(sorted(pairs))
    # The recent bars arrive before the full history, so a symbol with only those still counts as
    # unpriced: the caller asks again until the whole history is stored. Intraday bars are fetched
    # on demand, so they are not held to that.
    pending = _market_sync.history_pending([*parts, *pairs]) if interval is None else set()
    found: dict[str, Priced] = {}
    partial = 0
    for symbol, (major, divisor) in parts.items():
        series = closes.get(symbol.upper())
        if series is None:
            continue
        pair = f"{major}{valued.currency}=X".upper()
        if major == valued.currency:
            rate: tuple[list[str], list[float]] = ([], [])
        elif (stored := rates.get(pair)) is not None:
            rate = stored
        else:
            continue
        found[symbol] = Priced(series[0], [c / divisor for c in series[1]], *rate)
        partial += symbol.upper() in pending or pair in pending
    return found, len(steps) - len(found) + partial
