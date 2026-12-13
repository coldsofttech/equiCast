"""The Pro insights on a pie's or an account's diversification."""

from pydantic import BaseModel, Field


class ContributionResponse(BaseModel):
    """What one holding puts into one sector."""

    symbol: str = Field(description="The holding's ticker.", examples=["VOO"])
    name: str = Field(
        default="",
        max_length=200,
        description="The holding's full name; empty if unknown.",
        examples=["Vanguard S&P 500 ETF"],
    )
    value: float = Field(description="What it puts in, in the user's currency.", examples=[120.5])
    percent: float = Field(description="Its share of the sector, from 0 to 100.", examples=[62.0])
    via_fund: bool = Field(description="Whether it is held through this fund.", examples=[True])


class SectorContributorsResponse(BaseModel):
    """The holdings that make up one sector."""

    sector: str = Field(description="The sector.", examples=["Technology"])
    contributors: list[ContributionResponse] = Field(description="Its holdings, largest first.")
