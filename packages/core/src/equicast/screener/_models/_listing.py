"""A security the Screener lists."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Listing:
    """A security equiCast knows about, before any figures have been fetched for it."""

    symbol: str
    name: str
    instrument_type: str
    exchange: str = ""
    region: str = ""
    currency: str = ""
