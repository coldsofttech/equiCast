"""Find add-ons installed next to equiCast, by the ``equicast.addons`` entry-point group.

Add-ons installed with pip are found first. An add-ons folder, holding unpacked packages with
their metadata, is searched after them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from datetime import date
    from pathlib import Path

    from equicast.metrics._diversification import Diversification
    from equicast.risk import PortfolioRisk

_GROUP = "equicast.addons"


def use_addons_dir(path: Path) -> None:
    """Also look for add-ons in ``path``, after those installed with pip.

    Only pass a folder you trust: the code in it runs as part of equiCast. A missing folder is
    ignored.
    """
    import sys

    folder = str(path)
    if path.is_dir() and folder not in sys.path:
        sys.path.append(folder)


def _load_addons() -> dict[str, Any]:
    """Return every installed add-on by name. One that fails to load counts as absent.

    An add-on is a class taking one ``host`` argument. A broken add-on must never break
    equiCast.
    """
    from importlib.metadata import entry_points

    from equicast._license._host import _Host

    found: dict[str, Any] = {}
    for point in entry_points(group=_GROUP):
        if point.name not in found:
            try:
                found[point.name] = point.load()(_Host())
            except Exception:  # noqa: S112 - a broken add-on is treated as not installed
                continue
    return found


def risk_insights(found: PortfolioRisk) -> dict[str, Any] | None:
    """Return the Pro insights on ``found``, or ``None`` without a licensed add-on.

    The ``risk`` add-on provides ``analyse(found)``, returning a dictionary with the
    ``composition`` by level and the biggest ``contributors``.
    """
    addon = _load_addons().get("risk")
    if addon is None:
        return None
    try:
        return dict(addon.analyse(found))
    except Exception:
        from equicast._logs import _logger

        _logger.debug("the risk add-on failed", exc_info=True)
        return None


def ex_dividends_soon(
    symbols: Iterable[str], ex_dividend: Callable[[str], str], today: date
) -> dict[str, str] | None:
    """Return the symbols going ex-dividend soon, or ``None`` without a licensed add-on.

    The symbols come soonest first, each with its date. The ``watchlists`` add-on provides
    ``ex_dividends_soon(symbols, ex_dividend, today)``. A symbol the vendor cannot answer for is
    left out. Pass no symbols to learn only whether the add-on is licensed.
    """
    from equicast.errors import MarketDataError

    def known(symbol: str) -> str:
        try:
            return ex_dividend(symbol)
        except MarketDataError:
            return ""

    addon = _load_addons().get("watchlists")
    if addon is None:
        return None
    try:
        return dict(addon.ex_dividends_soon(symbols, known, today))
    except Exception:
        from equicast._logs import _logger

        _logger.debug("the watchlists add-on failed", exc_info=True)
        return None


def diversification_insights(found: Diversification) -> dict[str, Any] | None:
    """Return the Pro insights on ``found``, or ``None`` without a licensed add-on.

    The ``diversification`` add-on provides ``analyse(found)``, returning a dictionary with the
    ``sectors`` measures, the ``contributors`` per sector and the ``industries`` section.
    """
    addon = _load_addons().get("diversification")
    if addon is None:
        return None
    try:
        return dict(addon.analyse(found))
    except Exception:
        from equicast._logs import _logger

        _logger.debug("the diversification add-on failed", exc_info=True)
        return None
