"""Pies, their allocations, value over time and how a total value splits up."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._allocation import SectorWeight, Weight, by_group, by_sector, weighted_rates
    from equicast._classes import asset_class, cap_band, cap_bands
    from equicast.pies._history import PieHistory
    from equicast.pies._summary import day_change, realised_profit
    from equicast.pies._value_series import (
        Point,
        Priced,
        Step,
        build_value_series,
        first_trade_date,
    )

__all__ = [
    "PieHistory",
    "Point",
    "Priced",
    "SectorWeight",
    "Step",
    "Weight",
    "asset_class",
    "build_value_series",
    "by_group",
    "by_sector",
    "cap_band",
    "cap_bands",
    "day_change",
    "first_trade_date",
    "realised_profit",
    "weighted_rates",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "PieHistory": "equicast.pies._history",
    "Point": "equicast.pies._value_series",
    "Priced": "equicast.pies._value_series",
    "SectorWeight": "equicast._allocation",
    "Step": "equicast.pies._value_series",
    "Weight": "equicast._allocation",
    "asset_class": "equicast._classes",
    "build_value_series": "equicast.pies._value_series",
    "by_group": "equicast._allocation",
    "by_sector": "equicast._allocation",
    "cap_band": "equicast._classes",
    "cap_bands": "equicast._classes",
    "day_change": "equicast.pies._summary",
    "first_trade_date": "equicast.pies._value_series",
    "realised_profit": "equicast.pies._summary",
    "weighted_rates": "equicast._allocation",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
