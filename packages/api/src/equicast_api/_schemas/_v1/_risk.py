"""Risk levels of a holding, a pie or an account."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

RiskReason = Literal[
    "volatility",
    "drawdown",
    "anchor",
    "typical",
    "fixed",
    "no_history",
    "limited_history",
    "low_coverage",
]
UnratedReason = Literal["no_price", "no_history", "limited_history", "no_exchange_rate"]


class RiskWindowResponse(BaseModel):
    start: date = Field(description="First week measured.", examples=["2021-12-06"])
    end: date = Field(description="Last week measured.", examples=["2026-12-07"])


class RiskResponse(BaseModel):
    """A risk level from past price movements. Guidance only, not advice."""

    level: int | None = Field(
        description="1 (lowest risk) to 7, or null when not rated.", examples=[5]
    )
    name: str = Field(description="The level's name, or the not rated name.", examples=["Elevated"])
    description: str | None = Field(default=None, description="What the level means.")
    volatility: float | None = Field(
        default=None, description="Yearly volatility in percent.", examples=[17.4]
    )
    drawdown: float | None = Field(
        default=None, description="Worst fall from a peak, in percent.", examples=[24.9]
    )
    beta: float | None = Field(
        default=None, description="Holdings only: movement against the market.", examples=[1.08]
    )
    window: RiskWindowResponse | None = Field(
        default=None, description="The history measured. Null without history."
    )
    reason: RiskReason = Field(
        description="What decided the level, or why there is none.", examples=["volatility"]
    )
    limited_data: bool = Field(default=False, description="Too little history to measure.")
    anchored: bool = Field(
        default=False,
        description="The range allowed for this kind of instrument moved the measured level.",
    )
    type_label: str | None = Field(
        default=None,
        description="Holdings only: the kind of instrument it is rated as.",
        examples=["Individual shares"],
    )
    lowest_level: int | None = Field(
        default=None,
        description="Holdings only: lowest level its kind allows. Null when measured only.",
        examples=[4],
    )
    highest_level: int | None = Field(
        default=None,
        description="Holdings only: highest level its kind allows. Null when measured only.",
        examples=[7],
    )


class UnratedHoldingResponse(BaseModel):
    symbol: str = Field(examples=["NEWCO"])
    name: str = ""
    value: float | None = Field(description="Null when the holding has no price.")
    percent: float | None = Field(description="Share of the total value, 0 to 100.")
    reason: UnratedReason


class RiskCompositionResponse(BaseModel):
    level: int | None = Field(description="1 to 7, or null for the not rated holdings.")
    name: str = Field(examples=["Elevated"])
    value: float
    percent: float = Field(description="Share of the total value, 0 to 100.")


class RiskContributorResponse(BaseModel):
    symbol: str = Field(examples=["MSFT"])
    name: str = ""
    level: int | None = None
    percent: float = Field(description="Share of the total value, 0 to 100.")
    contribution: float = Field(description="Share of the combined volatility, in percent.")


class PortfolioRiskResponse(RiskResponse):
    total: float = Field(description="Value of the priced holdings, in the user's currency.")
    coverage: float = Field(description="Percentage of that value the level is measured from.")
    unrated: list[UnratedHoldingResponse] = Field(
        description="Holdings left out of the level, with why."
    )
    pro_locked: bool = Field(description="True when the Pro fields need a licensed add-on.")
    composition: list[RiskCompositionResponse] | None = Field(
        default=None, description="Pro: value by level."
    )
    contributors: list[RiskContributorResponse] | None = Field(
        default=None, description="Pro: the holdings adding most to the volatility."
    )
