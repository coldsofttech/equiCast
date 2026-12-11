"""Builds the sector allocation answer shared by a pie and an account."""

from typing import TYPE_CHECKING

from equicast_api._schemas._v1 import (
    CoverageResponse,
    SectorAllocationResponse,
    SectorWeightResponse,
    UnclassifiedResponse,
    WeightResponse,
)

if TYPE_CHECKING:
    from equicast import MarketSearch, Weight


def _weight(weight: Weight) -> WeightResponse:
    return WeightResponse(name=weight.name, value=weight.value, percent=weight.percent)


def _sector_allocation(
    values: dict[str, float | None], market: MarketSearch
) -> SectorAllocationResponse:
    from dataclasses import asdict

    from equicast import diversify

    found = diversify(values, market)
    return SectorAllocationResponse(
        total=found.total,
        sectors=[
            SectorWeightResponse(
                name=sector.name,
                value=sector.value,
                percent=sector.percent,
                industries=[_weight(industry) for industry in sector.industries],
            )
            for sector in found.sectors
        ],
        buckets=[_weight(bucket) for bucket in found.buckets],
        unclassified=[UnclassifiedResponse(**asdict(u)) for u in found.unclassified],
        coverage=CoverageResponse(**asdict(found.coverage)),
    )
