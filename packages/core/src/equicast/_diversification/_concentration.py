"""How concentrated sectors and industries are: the largest weight, the groups and a label."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._allocation import Weight
    from equicast._diversification._models import Diversification


@dataclass(frozen=True)
class Concentration:
    """How concentrated one kind of group (sectors, or industries) is.

    ``largest`` and ``coverage`` are percentages, at full precision. ``coverage`` is how much of
    the total value the groups cover. ``label`` is ``None`` when there are no groups. The label
    and its thresholds are guidance only.
    """

    groups: int
    largest: float
    largest_name: str
    coverage: float
    label: str | None


def label_for(largest: float, groups: int) -> str | None:
    """Return Well spread, Moderate or Concentrated for the largest weight and the group count.

    The thresholds come from the configuration, so only the configuration changes the label.
    """
    from equicast._config import _catalog as catalog

    if groups <= 0:
        return None
    rule = catalog._section("label", catalog._DIVERSIFICATION)
    names = catalog._section("names", catalog._DIVERSIFICATION)
    if largest >= rule["concentrated_min_largest"] or groups < rule["concentrated_max_groups"]:
        return names["concentrated"]
    if largest < rule["well_spread_max_largest"] and groups >= rule["well_spread_min_groups"]:
        return names["well_spread"]
    return names["moderate"]


def concentration_of(weights: list[Weight], coverage: float) -> Concentration:
    """Measure how concentrated ``weights`` are, each a percentage of the same whole."""
    top = max(weights, key=lambda w: w.percent, default=None)
    largest = top.percent if top else 0.0
    return Concentration(
        groups=len(weights),
        largest=largest,
        largest_name=top.name if top else "",
        coverage=coverage,
        label=label_for(largest, len(weights)),
    )


def industry_weights(found: Diversification) -> list[Weight]:
    """The industries of directly held stocks, as shares of their own total."""
    from equicast._allocation import Weight
    from equicast._diversification._lookthrough import _VIA_FUNDS

    totals: dict[str, float] = {}
    for sector in found.sectors:
        for industry in sector.industries:
            if industry.name != _VIA_FUNDS:
                totals[industry.name] = totals.get(industry.name, 0.0) + industry.value
    whole = sum(totals.values())
    if not whole:
        return []
    return [Weight(name, value, value / whole * 100) for name, value in totals.items()]


def concentrate(found: Diversification) -> tuple[Concentration, Concentration]:
    """Return how concentrated the sectors and the industries of ``found`` are.

    Only the equity part counts: non-equity value and what could not be classified are left out.
    Industries count directly held stocks only, as a fund's holdings carry no industry.
    """
    cover = found.coverage
    return (
        concentration_of(found.sectors, cover.direct + cover.funds),
        concentration_of(industry_weights(found), cover.direct),
    )
