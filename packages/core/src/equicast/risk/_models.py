"""The shapes of a risk rating and of the settings behind it."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import date


class RiskSource(StrEnum):
    """What decided a level."""

    VOLATILITY = "volatility"
    DRAWDOWN = "drawdown"
    ANCHOR = "anchor"  # the measured level was moved into the permitted range
    TYPICAL = "typical"  # too little history to measure
    FIXED = "fixed"


@dataclass(frozen=True)
class RiskLevel:
    """One of the seven levels."""

    level: int
    name: str
    description: str


@dataclass(frozen=True)
class RiskAnchor:
    """The levels a kind of instrument may take. All three are ``None`` when measured only."""

    key: str
    label: str
    typical: int | None = None
    lowest: int | None = None
    highest: int | None = None

    @property
    def fixed(self) -> bool:
        """Whether the kind has one level, whatever its history says."""
        return self.lowest is not None and self.lowest == self.highest

    @property
    def measured_only(self) -> bool:
        """Whether nothing limits the measured level."""
        return self.typical is None


@dataclass(frozen=True)
class RiskRule:
    """Keywords that place an instrument under an anchor."""

    anchor: str
    category: tuple[str, ...] = ()
    name: tuple[str, ...] = ()
    name_exclude: tuple[str, ...] = ()


@dataclass(frozen=True)
class RiskConfig:
    """The settings risk levels are worked out from. Percentages are out of 100."""

    not_rated: str
    levels: tuple[RiskLevel, ...]
    volatility_bounds: tuple[float, ...]
    drawdown_bounds: tuple[float, ...]
    drawdown_raise_when_above: int
    drawdown_raise_by: int
    frequency: str
    window_years: int
    min_weeks: int
    min_coverage_percent: float
    anchors: Mapping[str, RiskAnchor]
    fixed_types: Mapping[str, str]
    fallback_types: Mapping[str, str]
    rules: tuple[RiskRule, ...]


@dataclass(frozen=True)
class RiskRating:
    """The risk level of a holding, pie or account. ``level`` is ``None`` when not rated.

    ``volatility`` (yearly) and ``max_drawdown`` (worst fall) are in percent. ``anchored`` means
    the permitted range moved the measured level. ``type_label``, ``lowest_level`` and
    ``highest_level`` describe the range of a holding's kind; the levels are ``None`` when it
    is measured only, and all three are unset for a pie or account.
    """

    level: int | None
    name: str
    source: RiskSource | None = None
    volatility: float | None = None
    max_drawdown: float | None = None
    beta: float | None = None
    window_start: date | None = None
    window_end: date | None = None
    limited_data: bool = False
    anchored: bool = False
    type_label: str | None = None
    lowest_level: int | None = None
    highest_level: int | None = None
