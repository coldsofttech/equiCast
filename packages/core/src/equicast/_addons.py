"""Find add-ons installed next to equiCast, by the ``equicast.addons`` entry-point group."""

from __future__ import annotations

from typing import Any

_GROUP = "equicast.addons"


def _addon(name: str) -> Any | None:
    """Return the add-on registered under ``name``, or ``None`` if it is missing or unusable.

    An add-on is a class taking one ``host`` argument. A missing, broken or unlicensed add-on
    must never break equiCast, so every failure to load it counts as absent.
    """
    from importlib.metadata import entry_points

    for point in entry_points(group=_GROUP):
        if point.name == name:
            try:
                return point.load()(None)
            except Exception:
                return None
    return None


def concentration_measures(percents: list[float]) -> dict[str, float] | None:
    """Return the Pro concentration measures of ``percents``, or ``None`` without a licensed add-on.

    The ``diversification`` add-on provides ``concentration_measures(percents)``, returning
    ``effective_number`` and ``top3_share``.
    """
    addon = _addon("diversification")
    if addon is None or not percents:
        return None
    try:
        return dict(addon.concentration_measures(percents))
    except Exception:
        return None
