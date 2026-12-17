"""How a pie's or an account's value is spread across sectors and industries."""

import datetime

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._users._accounts._concentration import ConcentrationResponse
from equicast_api._schemas._v1._users._accounts._insights import (
    SectorContributorsResponse,
)


class WeightResponse(BaseModel):
    """One slice of the total."""

    name: str = Field(
        description="The group, such as a sector or industry.", examples=["Technology"]
    )
    value: float = Field(description="What it is worth, in the user's currency.", examples=[532.77])
    percent: float = Field(description="Its share of the total, from 0 to 100.", examples=[100.0])
    rounded_percent: float | None = Field(
        default=None,
        description="`percent` rounded for display, so the shown shares total 100.",
        examples=[100.0],
    )


class AllocationResponse(BaseModel):
    """The total value spread across groups, such as asset classes or market cap bands."""

    total: float = Field(
        description="What everything counted is worth, in the user's currency.", examples=[532.77]
    )
    items: list[WeightResponse] = Field(description="Each group, in the order it is shown.")
    pending: bool = Field(
        default=False,
        description="True while some of the market data is not stored yet, so the answer is "
        "partial; it is being fetched, so ask again shortly.",
    )


class SectorWeightResponse(WeightResponse):
    """A sector's slice, with the industries inside it."""

    industries: list[WeightResponse] = Field(description="Its industries, largest first.")


class UnclassifiedResponse(BaseModel):
    """A holding, or part of one, that could not be classified."""

    symbol: str = Field(description="Ticker.", examples=["VOO"])
    value: float | None = Field(
        description="What it is worth, or `null` when it has no price.", examples=[120.5]
    )
    reason: str = Field(description="`no_price`, `no_data` or `unavailable`.", examples=["no_data"])


class CoverageResponse(BaseModel):
    """How much of the value is classified, each from 0 to 100."""

    direct: float = Field(description="In sectors through shares held.", examples=[40.0])
    funds: float = Field(description="In sectors through funds.", examples=[45.0])
    non_equity: float = Field(description="Fixed income, cash and other assets.", examples=[10.0])
    unclassified: float = Field(description="Priced but not classified.", examples=[5.0])


class IndustrySectionResponse(BaseModel):
    """The industries of directly held stocks, sector by sector."""

    concentration: ConcentrationResponse = Field(
        description="How concentrated the industries are. `coverage` is the share held directly."
    )
    sectors: list[SectorWeightResponse] = Field(
        description="Each sector with its industries, re-based to 100 within the sector."
    )


class SectorAllocationResponse(BaseModel):
    """The total value spread across sectors, with what is not in a sector kept apart."""

    total: float = Field(
        description="What everything counted is worth, in the user's currency.", examples=[532.77]
    )
    sectors: list[WeightResponse] = Field(
        description="Each sector, largest first, as a share of the value classified into sectors."
    )
    buckets: list[WeightResponse] = Field(
        description="`Fixed income`, `Cash` and `Other assets`, as shares of the total."
    )
    unclassified: list[UnclassifiedResponse] = Field(description="What could not be classified.")
    coverage: CoverageResponse = Field(description="How much of the value is classified.")
    sector_concentration: ConcentrationResponse = Field(
        description="How concentrated the sectors are, with a label that is guidance only."
    )
    as_of: datetime.date | None = Field(
        default=None,
        description="When the oldest fund figures used were fetched; `null` without funds.",
        examples=["2026-09-30"],
    )
    stale: bool = Field(default=False, description="Whether those fund figures may be out of date.")
    pro_locked: bool = Field(
        description="Whether the Pro fields are withheld, as no licensed add-on supplies them."
    )
    contributors: list[SectorContributorsResponse] | None = Field(
        default=None, description="Pro: the holdings behind each sector; `null` when locked."
    )
    industries: IndustrySectionResponse | None = Field(
        default=None, description="Pro: the industry section; `null` when locked."
    )
    pending: bool = Field(
        default=False,
        description="True while some of the market data is not stored yet, so the answer is "
        "partial; it is being fetched, so ask again shortly.",
    )
