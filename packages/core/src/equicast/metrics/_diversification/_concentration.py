"""How concentrated sectors are: the largest weight, the groups and a label."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast.holdings._allocation import Weight
    from equicast.metrics._diversification._models import Diversification


@dataclass(frozen=True)
class Concentration:
    """How concentrated one kind of group, such as sectors, is.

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
        return str(names["concentrated"])
    if largest < rule["well_spread_max_largest"] and groups >= rule["well_spread_min_groups"]:
        return str(names["well_spread"])
    return str(names["moderate"])


def concentration_of(weights: Sequence[Weight], coverage: float) -> Concentration:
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


def concentrate(found: Diversification) -> Concentration:
    """Return how concentrated the sectors of ``found`` are.

    Only the equity part counts: non-equity value and what could not be classified are left out.
    """
    cover = found.coverage
    return concentration_of(found.sectors, cover.direct + cover.funds)
