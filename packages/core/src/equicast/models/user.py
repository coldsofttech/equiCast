"""The user account model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    """A stored account."""

    id: int
    username: str
