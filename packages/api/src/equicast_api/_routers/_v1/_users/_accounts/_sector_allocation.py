"""Builds the sector allocation answer shared by a pie and an account."""

from typing import TYPE_CHECKING, Any

from equicast_api._schemas._v1 import (
    ConcentrationResponse,
    CoverageResponse,
    SectorAllocationResponse,
    UnclassifiedResponse,
    WeightResponse,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast import Diversification, Weight

    from equicast_api._schemas._v1 import IndustrySectionResponse, SectorContributorsResponse
    from equicast_api._stored_market import StoredMarket


def _weight(weight: Weight, shown: float | None = None) -> WeightResponse:
    return WeightResponse(
        name=weight.name, value=weight.value, percent=weight.percent, rounded_percent=shown
    )


def _weights(weights: Sequence[Weight]) -> list[WeightResponse]:
    """Answer ``weights`` with rounded percentages that total 100."""
    from equicast import rounded_percents

    shown = rounded_percents([w.percent for w in weights])
    return [_weight(weight, shown[n]) for n, weight in enumerate(weights)]


def _industries(data: dict[str, Any], coverage: float) -> IndustrySectionResponse:
    from equicast import label_for, rounded_percents

    from equicast_api._schemas._v1 import IndustrySectionResponse

    found = IndustrySectionResponse.model_validate(
        {
            "concentration": {
                **data,
                "coverage": coverage,
                "label": label_for(data["largest"], data["groups"]),
            },
            "sectors": data["sectors"],
        }
    )
    groups: list[Sequence[WeightResponse]] = [found.sectors]
    groups += [sector.industries for sector in found.sectors]
    for weights in groups:
        shown = rounded_percents([w.percent for w in weights])
        for weight, percent in zip(weights, shown, strict=True):
            weight.rounded_percent = percent
    return found


def _insights(
    found: Diversification,
) -> tuple[dict[str, Any], list[SectorContributorsResponse], IndustrySectionResponse] | None:
    """Return the Pro measures, contributors and industry section, or ``None`` when locked."""
    from equicast import diversification_insights

    from equicast_api._schemas._v1 import SectorContributorsResponse

    data = diversification_insights(found)
    if data is None:
        return None
    try:
        measures = {
            name: data["sectors"][name]
            for name in ("effective_number", "largest", "largest_name", "top3_share")
        }
        contributors = [
            SectorContributorsResponse.model_validate(row) for row in data["contributors"]
        ]
        for sector in contributors:
            for held in sector.contributors:
                held.name = found.names.get(held.symbol, "")[:200]
        return measures, contributors, _industries(data["industries"], found.coverage.direct)
    except KeyError, TypeError, ValueError:
        # An add-on that answers in another shape must not break the free answer.
        import logging

        logging.getLogger(__name__).warning("Ignoring the add-on's insights", exc_info=True)
        return None


def _sector_allocation(
    values: dict[str, float | None], market: StoredMarket
) -> SectorAllocationResponse:
    from dataclasses import asdict

    from equicast import concentrate, diversify

    found = diversify(values, market)  # type: ignore[arg-type]
    free = asdict(concentrate(found))
    del free["largest"], free["largest_name"]
    insights = _insights(found)
    measures, contributors, industries = insights or ({}, None, None)
    return SectorAllocationResponse(
        total=found.total,
        sectors=_weights(found.sectors),
        buckets=[_weight(bucket) for bucket in found.buckets],
        unclassified=[UnclassifiedResponse(**asdict(u)) for u in found.unclassified],
        coverage=CoverageResponse(**asdict(found.coverage)),
        sector_concentration=ConcentrationResponse(**free, **measures),
        as_of=found.as_of,
        stale=found.stale,
        pro_locked=insights is None,
        pending=market.pending,
        contributors=contributors,
        industries=industries,
    )
