"""Models for ``/api/v1/users/{user_id}/accounts``."""

from typing import Literal

from pydantic import BaseModel, Field


class AccountCreate(BaseModel):
    name: str = Field(max_length=100, examples=["Stocks & Shares ISA"])
    description: str = Field(default="", max_length=500, description="Optional notes.")
    account_type: Literal["ISA", "GIA", "SIPP", "LISA", "JISA"] = Field(
        description="Type of account."
    )
    vendor: str = Field(default="", max_length=100, examples=["Vanguard"])
    icon: str | None = Field(
        default=None,
        max_length=100,
        description="Bootstrap icon, such as 'bs:BsBank'.",
        examples=["bs:BsBank"],
    )


class AccountResponse(BaseModel):
    id: int
    name: str
    description: str = ""
    account_type: str
    vendor: str = ""
    icon: str | None = None
