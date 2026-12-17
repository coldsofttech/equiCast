"""Path and header parameters the market routes share."""

from __future__ import annotations

from typing import Annotated

from equicast.market import Provider
from fastapi import Header, Path

Symbol = Annotated[str, Path(max_length=20, description="Ticker.", examples=["AAPL"])]
ProviderHeader = Annotated[
    Provider, Header(description="The market data provider the signed-in user chose.")
]
