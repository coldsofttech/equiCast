"""A security the user holds."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HeldInstrument:
    """One ticker held in any account or pie, with what the holding knows about it."""

    symbol: str
    name: str = ""
    instrument_type: str = ""
    website: str = ""
