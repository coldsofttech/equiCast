"""Quote model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Quote:
    """The latest price of one security and the close before it."""

    price: float
    previous_close: float | None = None
    currency: str = ""
