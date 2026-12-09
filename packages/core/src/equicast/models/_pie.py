"""The pie model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Pie:
    """A named slice of an account."""

    id: int
    account_id: int
    name: str
    description: str = ""
    icon: str | None = None
