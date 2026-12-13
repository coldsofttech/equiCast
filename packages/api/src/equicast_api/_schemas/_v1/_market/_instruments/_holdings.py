"""What an ETF or mutual fund holds."""

import datetime

from pydantic import BaseModel, Field


class FundHoldingResponse(BaseModel):
    """One of a fund's largest holdings."""

    symbol: str = Field(description="Ticker, empty if the vendor gives none.", examples=["AAPL"])
    name: str = Field(description="Name.", examples=["Apple Inc"])
    weight: float = Field(description="Percentage of the fund.", examples=[7.7])


class FundSectorWeightResponse(BaseModel):
    """How much of a fund is in one sector."""

    sector: str = Field(description="Sector.", examples=["Technology"])
    weight: float = Field(description="Percentage of the fund.", examples=[38.3])


class AssetAllocationResponse(BaseModel):
    """How a fund splits between asset classes, in percentages."""

    stocks: float = Field(description="Shares.", examples=[99.89])
    bonds: float = Field(description="Bonds.", examples=[0])
    cash: float = Field(description="Cash.", examples=[0.07])
    other: float = Field(description="Anything else.", examples=[0.05])


class FundHoldingsResponse(BaseModel):
    """A fund's holdings; the lists are empty and the allocation null where there is no data."""

    top_holdings: list[FundHoldingResponse] = Field(
        default_factory=list, description="Largest holdings, largest first."
    )
    sector_weights: list[FundSectorWeightResponse] = Field(
        default_factory=list, description="Sectors, largest first."
    )
    asset_allocation: AssetAllocationResponse | None = Field(
        default=None, description="Split by asset class."
    )
    as_of: datetime.date | None = Field(
        default=None, description="When the figures were taken, if the vendor says."
    )
