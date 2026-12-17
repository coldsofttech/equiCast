"""The icons of an account's holdings, read from the market database."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class HoldingIconsResponse(BaseModel):
    """The icon link of each holding whose website is stored."""

    icons: dict[
        Annotated[str, StringConstraints(max_length=64)],
        Annotated[str, StringConstraints(max_length=600)] | None,
    ] = Field(
        description="By the holding's ticker, in upper case: the link to its company icon, or "
        "null when its website is not stored yet. Nothing here waits on the market data vendor.",
        examples=[{"AAPL": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com", "XYZ": None}],
    )
