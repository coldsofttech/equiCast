"""Works out how far goals have got from what their accounts and pies are worth."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

    from equicast.models import Goal, GoalProgress, GoalSource

    #: A source's ``(account_id, pie_id)``, one of which is ``None``.
    _Key = tuple[int | None, int | None]


def _key(source: GoalSource) -> _Key:
    return source.account_id, source.pie_id


def _share(source: GoalSource, value: float) -> float:
    """Return what the share takes of an account or pie worth ``value``."""
    if source.share_type == "percent":
        return value * source.share_value / 100
    return min(source.share_value, value)


def _over_allocated(goals: list[Goal]) -> set[_Key]:
    """Return the accounts and pies whose shares across active goals pass 100%."""
    totals: dict[_Key, float] = {}
    for goal in goals:
        if goal.status != "active":
            continue
        for source in goal.sources:
            if source.share_type == "percent":
                totals[_key(source)] = totals.get(_key(source), 0.0) + source.share_value
    # A little slack, so that shares such as three thirds are not reported for rounding alone.
    return {key for key, total in totals.items() if total > 100 + 1e-6}


def _progress(
    goal: Goal, worth: dict[_Key, tuple[float, int]], over: set[_Key], today: date
) -> GoalProgress:
    """Return the goal's progress; ``worth`` holds each source's value and unpriced holdings."""
    from datetime import date as Date

    from equicast.models import GoalContribution, GoalProgress

    contributions = tuple(
        GoalContribution(source, _share(source, worth.get(_key(source), (0.0, 0))[0]))
        for source in goal.sources
    )
    current = sum(item.value for item in contributions)
    target = goal.target_amount
    days_left = None
    if goal.target_date is not None:
        days_left = (Date.fromisoformat(goal.target_date) - today).days
    return GoalProgress(
        goal=goal,
        current_value=current,
        percent=current / target * 100 if target > 0 else 0.0,
        remaining=max(target - current, 0.0),
        over=max(current - target, 0.0),
        days_left=days_left,
        contributions=contributions,
        over_allocated=tuple(s for s in goal.sources if _key(s) in over),
        unpriced_count=sum(worth.get(_key(s), (0.0, 0))[1] for s in goal.sources),
    )
