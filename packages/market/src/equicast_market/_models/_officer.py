"""Officer model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Officer:
    """A named executive and their title."""

    name: str
    role: str
