"""Index comparison, which the licensed ``benchmark`` add-on unlocks."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable


def benchmark_available() -> bool:
    """Whether a holding, pie or account may be compared with a market index."""
    return _licensed_addon() is not None


def benchmark_history[T](symbol: str, history: Callable[[str], T]) -> T | None:
    """Return the history of an index to compare with, or ``None`` without a licensed add-on.

    The ``benchmark`` add-on provides ``require()``, which raises without a license, and
    ``history(symbol, history)``. What ``history`` raises is passed on.
    """
    addon = _licensed_addon()
    if addon is None:
        return None
    result: T = addon.history(symbol, history)
    return result


def _licensed_addon() -> Any | None:
    from equicast._addons._loader import _load_addons

    addon = _load_addons().get("benchmark")
    if addon is None:
        return None
    try:
        addon.require()
    except Exception:
        from equicast._logs import _logger

        _logger.debug("the benchmark add-on is not usable", exc_info=True)
        return None
    return addon
