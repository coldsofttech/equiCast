"""Requests and responses for goals."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

GoalPurpose = Literal[
    "buy_home",
    "buy_car",
    "holiday",
    "emergency_fund",
    "retirement",
    "education",
    "wedding",
    "other",
]
GoalStatus = Literal["active", "achieved", "archived"]
_Share = Literal["percent", "amount"]
_Id = Annotated[int, Field(ge=1, le=2**63 - 1, examples=[1])]
_Money = Annotated[float, Field(gt=0, allow_inf_nan=False, examples=[25000])]


class GoalSourceDetails(BaseModel):
    """The share of an account, or of a pie, that funds a goal. Give exactly one of the two."""

    account_id: _Id | None = Field(default=None, description="The account.")
    pie_id: _Id | None = Field(default=None, description="The pie.")
    share_type: _Share = Field(description="A percentage, or a fixed sum in the user's currency.")
    share_value: _Money = Field(description="At most 100 for a percentage.", examples=[50])


class GoalSources(BaseModel):
    """Everything that funds a goal, replacing what did before."""

    sources: list[GoalSourceDetails] = Field(max_length=500)


class GoalDetails(BaseModel):
    """The details of a new goal."""

    name: str = Field(max_length=80, examples=["House deposit"])
    purpose: GoalPurpose
    target_amount: _Money = Field(description="In the user's currency.")
    target_date: date | None = Field(default=None, examples=["2030-01-31"])
    custom_purpose: str = Field(default="", max_length=40, description="Needed for 'other'.")
    description: str = Field(default="", max_length=500, description="Optional notes.")
    sources: list[GoalSourceDetails] = Field(default_factory=list, max_length=500)
    icon: str | None = Field(default=None, max_length=100, examples=["bs:BsHouse"])


class GoalChanges(BaseModel):
    """The details to change; those left out stay as they are."""

    name: str | None = Field(default=None, max_length=80)
    purpose: GoalPurpose | None = None
    target_amount: _Money | None = None
    target_date: date | None = Field(default=None, description="Null to clear it.")
    custom_purpose: str | None = Field(default=None, max_length=40)
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(default=None, max_length=100, description="Null to clear it.")


class GoalOrder(BaseModel):
    """Every goal id, in the order wanted."""

    ids: list[_Id] = Field(description="Each goal id once.")


class GoalSourceResponse(BaseModel):
    """A source and what it adds to the goal now."""

    account_id: int | None
    pie_id: int | None
    share_type: _Share
    share_value: float
    name: str = Field(description="The name of the account or pie.")
    pie_account_id: int | None = Field(description="The account of a pie source.")
    value: float = Field(description="What it adds now, in the user's currency.")
    over_allocated: bool = Field(
        description="Percentage shares of it across active goals pass 100%."
    )


class GoalResponse(BaseModel):
    """A goal and how far it has got. Money is in the user's currency."""

    id: int
    name: str
    purpose: GoalPurpose
    custom_purpose: str
    description: str
    icon: str | None
    target_amount: float
    target_date: date | None
    status: GoalStatus
    achieved_at: str | None
    position: int
    created_at: str
    updated_at: str
    currency: str
    current_value: float
    percent: float = Field(description="Of the target; may pass 100.")
    remaining: float
    over: float = Field(description="How much past the target.")
    days_left: int | None = Field(description="Negative once the target date has passed.")
    unpriced_count: int = Field(description="Funding holdings valued at cost for lack of a price.")
    sources: list[GoalSourceResponse]
