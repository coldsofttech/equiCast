"""The user account model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    """A stored account."""

    id: int
    username: str
    first_name: str = ""
    last_name: str = ""
    picture: bytes | None = None
    picture_type: str | None = None
