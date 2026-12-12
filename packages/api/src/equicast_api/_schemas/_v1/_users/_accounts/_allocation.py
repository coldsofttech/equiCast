"""How a pie's or an account's value is spread across sectors and industries."""

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._users._accounts._concentration import ConcentrationResponse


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


class SectorAllocationResponse(BaseModel):
    """The total value spread across sectors, with what is not in a sector kept apart."""

    total: float = Field(
        description="What everything counted is worth, in the user's currency.", examples=[532.77]
    )
    sectors: list[SectorWeightResponse] = Field(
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
    industry_concentration: ConcentrationResponse = Field(
        description="How concentrated the industries of directly held stocks are."
    )
