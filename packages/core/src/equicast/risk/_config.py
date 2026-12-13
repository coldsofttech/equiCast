"""Read ``risk.core.toml`` and check that it makes sense."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

from equicast.risk._models import RiskAnchor, RiskConfig, RiskLevel, RiskRule

if TYPE_CHECKING:
    from collections.abc import Mapping
    from typing import Any

_LEVELS = list(range(1, 8))


@cache
def risk_config() -> RiskConfig:
    """Return the risk settings shipped with equiCast, read once.

    Raises ``ValueError`` when the file is malformed.
    """
    from equicast._config import _catalog as catalog

    return _parse(catalog._read_toml(catalog._RISK))


def _parse(data: Mapping[str, Any]) -> RiskConfig:
    """Build the settings from the file's tables, raising ``ValueError`` on anything wrong."""
    try:
        config = _build(data)
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"Risk settings are incomplete or mistyped: {error!r}") from error
    _check(config)
    return config


def _build(data: Mapping[str, Any]) -> RiskConfig:
    drawdown, history = data["drawdown"], data["history"]
    return RiskConfig(
        not_rated=data["not_rated"],
        levels=tuple(RiskLevel(**entry) for entry in data["levels"]),
        volatility_bounds=tuple(data["volatility"]["upper_bounds"]),
        drawdown_bounds=tuple(drawdown["upper_bounds"]),
        drawdown_raise_when_above=drawdown["raise_when_above"],
        drawdown_raise_by=drawdown["raise_by"],
        frequency=history["frequency"],
        window_years=history["window_years"],
        min_weeks=history["min_weeks"],
        min_coverage_percent=data["portfolio"]["min_coverage_percent"],
        anchors={key: RiskAnchor(key, **entry) for key, entry in data["anchors"].items()},
        fixed_types=dict(data["types"]["fixed"]),
        fallback_types=dict(data["types"]["fallback"]),
        rules=tuple(
            RiskRule(
                anchor=rule["anchor"],
                **{key: tuple(value) for key, value in rule.items() if key != "anchor"},
            )
            for rule in data["rules"]
        ),
    )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"Risk settings: {message}")


def _levels_fit(anchor: RiskAnchor) -> bool:
    """Whether an anchor has all three levels in order, or none."""
    low, typical, high = anchor.lowest, anchor.typical, anchor.highest
    if low is None or typical is None or high is None:
        return low is None and typical is None and high is None
    return 1 <= low <= typical <= high <= 7


def _check(config: RiskConfig) -> None:
    from itertools import pairwise

    _require([item.level for item in config.levels] == _LEVELS, "levels must be 1 to 7 in order")
    for label, bounds in (
        ("volatility", config.volatility_bounds),
        ("drawdown", config.drawdown_bounds),
    ):
        _require(len(bounds) == 6, f"{label} needs six boundaries")
        _require(
            bounds[0] > 0 and all(low < high for low, high in pairwise(bounds)),
            f"{label} boundaries must be positive and increasing",
        )
    _require(config.drawdown_raise_when_above >= 1, "raise_when_above must be at least 1")
    _require(config.drawdown_raise_by >= 0, "raise_by cannot be negative")
    _require(config.frequency == "weekly", "only weekly returns are supported")
    _require(0 < config.min_weeks <= config.window_years * 52, "min_weeks must fit the window")
    _require(0 <= config.min_coverage_percent <= 100, "coverage must be a percentage")
    for anchor in config.anchors.values():
        _require(
            _levels_fit(anchor),
            f"anchor {anchor.key!r} needs 1 <= lowest <= typical <= highest <= 7",
        )
    used = [*config.fixed_types.values(), *config.fallback_types.values()]
    for rule in config.rules:
        _require(bool(rule.category or rule.name), "a rule needs category or name keywords")
        used.append(rule.anchor)
    unknown = sorted(set(used) - set(config.anchors))
    _require(not unknown, f"unknown anchors {unknown}")
    _require("measured" in config.anchors, "a 'measured' anchor is required")
    _require(config.anchors["measured"].measured_only, "'measured' cannot have levels")
