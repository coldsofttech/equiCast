"""Market data models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Instrument:
    """A tradable security, such as a stock or an ETF."""

    symbol: str
    name: str = ""
    exchange: str = ""
    instrument_type: str = ""
    website: str = ""
