"""Models for ``/api/v1/users/{user_id}/accounts/{account_id}/pies``."""

from pydantic import BaseModel, Field


class PieCreate(BaseModel):
    name: str = Field(max_length=100, examples=["Tech giants"])
    description: str = Field(default="", max_length=500, description="Optional notes.")
    icon: str | None = Field(
        default=None,
        max_length=100,
        description="Bootstrap icon, such as 'bs:BsBank'.",
        examples=["bs:BsBank"],
    )


class PieResponse(BaseModel):
    id: int
    name: str
    description: str = ""
    icon: str | None = None
