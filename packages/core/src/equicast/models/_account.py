"""The investment account model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Account:
    """An investment account such as an ISA, owned by a user."""

    id: int
    user_id: int
    name: str
    account_type: str
    description: str = ""
    vendor: str = ""
    icon: str | None = None
