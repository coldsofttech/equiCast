"""A pie's own details, with nothing valued."""

from pydantic import BaseModel, Field


class PieInfoResponse(BaseModel):
    """A pie's own details and the name of the account it sits in."""

    id: int
    name: str
    description: str = ""
    icon: str | None = None
    account_name: str = Field(description="Name of the account the pie belongs to.")
    has_transactions: bool = Field(
        default=False, description="Whether the pie has at least one transaction."
    )
