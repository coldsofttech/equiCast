"""What the second step looks up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class _Lookup:
    """What the second step looks up for one security.

    That is its website, its growth, a fund's own facts, or any of them.
    """

    symbol: str
    website: bool
    growth: bool
    sized: bool = True  # whether its market cap is known
    fund: bool = False  # whether what a fund says about itself is due
