"""What a sign-in screen shows for an account before anyone is logged in."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UserProfile:
    """The username and picture of one account."""

    username: str
    picture: bytes | None = None
    picture_type: str | None = None
