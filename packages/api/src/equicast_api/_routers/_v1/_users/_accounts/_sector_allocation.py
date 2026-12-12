"""Builds the sector allocation answer shared by a pie and an account."""

from typing import TYPE_CHECKING

from equicast_api._schemas._v1 import (
    ConcentrationResponse,
    CoverageResponse,
    SectorAllocationResponse,
    SectorWeightResponse,
    UnclassifiedResponse,
    WeightResponse,
)

if TYPE_CHECKING:
    from equicast import Concentration, MarketSearch, Weight


def _weight(weight: Weight, shown: float | None = None) -> WeightResponse:
    return WeightResponse(
        name=weight.name, value=weight.value, percent=weight.percent, rounded_percent=shown
    )


def _concentration(
    found: Concentration, percents: list[float]
) -> ConcentrationResponse:
    """Add the Pro measures when a licensed add-on supplies them."""
    from dataclasses import asdict

    from equicast import concentration_measures

    extra = concentration_measures(percents) or {}
    return ConcentrationResponse(
        **asdict(found),
        effective_number=extra.get("effective_number"),
        top3_share=extra.get("top3_share"),
    )


def _sector_allocation(
    values: dict[str, float | None], market: MarketSearch
) -> SectorAllocationResponse:
    from dataclasses import asdict

    from equicast import concentrate, diversify, industry_weights, rounded_percents

    found = diversify(values, market)
    by_sector, by_industry = concentrate(found)
    shown = rounded_percents([s.percent for s in found.sectors])
    industries = {
        id(s): rounded_percents([i.percent for i in s.industries]) for s in found.sectors
    }
    direct = [w.percent for w in industry_weights(found)]
    return SectorAllocationResponse(
        total=found.total,
        sectors=[
            SectorWeightResponse(
                name=sector.name,
                value=sector.value,
                percent=sector.percent,
                rounded_percent=shown[n],
                industries=[
                    _weight(industry, industries[id(sector)][k])
                    for k, industry in enumerate(sector.industries)
                ],
            )
            for n, sector in enumerate(found.sectors)
        ],
        buckets=[_weight(bucket) for bucket in found.buckets],
        unclassified=[UnclassifiedResponse(**asdict(u)) for u in found.unclassified],
        coverage=CoverageResponse(**asdict(found.coverage)),
        sector_concentration=_concentration(by_sector, [s.percent for s in found.sectors]),
        industry_concentration=_concentration(by_industry, direct),
    )
