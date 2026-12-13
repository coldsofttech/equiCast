"""How concentrated a pie's or an account's sectors and industries are."""

from pydantic import BaseModel, Field


class ConcentrationResponse(BaseModel):
    """How concentrated one kind of group is. The label is guidance, not advice."""

    groups: int = Field(description="How many groups there are.", examples=[8])
    largest: float | None = Field(
        default=None,
        description="Pro: the largest group's share, from 0 to 100.",
        examples=[31.2],
    )
    largest_name: str | None = Field(
        default=None, description="Pro: the largest group.", examples=["Technology"]
    )
    coverage: float = Field(
        description="How much of the total value the groups cover, from 0 to 100.", examples=[85.0]
    )
    label: str | None = Field(
        description="`Well spread`, `Moderate` or `Concentrated`; `null` with no groups.",
        examples=["Moderate"],
    )
    effective_number: float | None = Field(
        default=None,
        description="Pro: how many equally sized groups would be as spread (1 / sum of squares).",
        examples=[5.4],
    )
    top3_share: float | None = Field(
        default=None,
        description="Pro: the three largest groups' combined share, from 0 to 100.",
        examples=[62.0],
    )
