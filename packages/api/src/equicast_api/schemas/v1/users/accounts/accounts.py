"""Models for ``/api/v1/users/{user_id}/accounts``."""


from pydantic import BaseModel, Field


class AccountCreate(BaseModel):
    name: str = Field(max_length=100, examples=["Stocks & Shares ISA"])
    description: str = Field(default="", max_length=500, description="Optional notes.")
    account_type: str = Field(
        max_length=20, description="Code of the account type, from the settings options."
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
