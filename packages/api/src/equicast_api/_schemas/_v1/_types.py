"""Field types the request and response schemas share."""

from typing import Annotated

from pydantic import Field

Id = Annotated[int, Field(ge=1, le=2**63 - 1, examples=[1])]
Symbol = Annotated[str, Field(max_length=32, examples=["AAPL"])]
Money = Annotated[float, Field(gt=0, allow_inf_nan=False, examples=[25000])]
