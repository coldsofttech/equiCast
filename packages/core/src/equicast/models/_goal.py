"""The goal models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GoalSource:
    """The share of an account, or of a pie, that funds a goal.

    Give exactly one of ``account_id`` and ``pie_id``. ``share_type`` is ``"percent"`` or
    ``"amount"``, a fixed sum in the user's currency that is capped at what is there.
    """

    share_type: str
    share_value: float
    account_id: int | None = None
    pie_id: int | None = None


@dataclass(frozen=True)
class Goal:
    """A target a user is saving towards. ``status`` is active, achieved or archived."""

    id: int
    name: str
    purpose: str
    custom_purpose: str
    description: str
    target_amount: float
    target_date: str | None
    status: str
    achieved_at: str | None
    position: int
    created_at: str
    updated_at: str
    sources: tuple[GoalSource, ...] = ()
    icon: str | None = None


@dataclass(frozen=True)
class GoalContribution:
    """What one source adds to a goal now, in the user's currency."""

    source: GoalSource
    value: float


@dataclass(frozen=True)
class GoalProgress:
    """How far a goal has got. Money is in the user's currency.

    ``percent`` of the target is not capped at 100. ``days_left`` is negative once the target date
    has passed and ``None`` without one. ``over_allocated`` lists the goal's sources whose
    percentage shares across active goals pass 100%. ``unpriced_count`` is the number of funding
    holdings valued at cost because their price is unknown.
    """

    goal: Goal
    current_value: float
    percent: float
    remaining: float
    over: float
    days_left: int | None
    contributions: tuple[GoalContribution, ...]
    over_allocated: tuple[GoalSource, ...]
    unpriced_count: int
