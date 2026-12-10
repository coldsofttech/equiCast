from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from equicast.errors import UnknownAccountError, UnknownGoalError, ValidationError
from equicast.models import GoalSource

if TYPE_CHECKING:
    from types import SimpleNamespace

    from equicast.models import Goal


def _add(money: SimpleNamespace, name: str = "House", **kwargs: Any) -> Goal:
    goal: Goal = money.store._create(1, name, "buy_home", kwargs.pop("target", 5000), **kwargs)
    return goal


def test_a_goal_keeps_its_details_and_sources(money: SimpleNamespace) -> None:
    source = GoalSource("percent", 50, account_id=money.account)
    goal = _add(money, target_date="2030-01-31", sources=[source])
    assert (goal.name, goal.status, goal.target_date) == ("House", "active", "2030-01-31")
    assert goal.sources == (source,)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": " "},
        {"purpose": "yacht"},
        {"purpose": "other"},
        {"target_amount": 0},
        {"target_date": "soon"},
    ],
)
def test_invalid_details_are_refused(money: SimpleNamespace, changes: dict[str, object]) -> None:
    details = {"name": "House", "purpose": "buy_home", "target_amount": 5000, **changes}
    with pytest.raises(ValidationError):
        money.store._create(1, **details)


def test_a_pie_cannot_join_its_own_account(money: SimpleNamespace) -> None:
    sources = [
        GoalSource("percent", 50, account_id=money.account),
        GoalSource("percent", 50, pie_id=money.pie),
    ]
    with pytest.raises(ValidationError):
        _add(money, sources=sources)


def test_another_users_account_and_goal_are_unknown(money: SimpleNamespace) -> None:
    goal = _add(money)
    with pytest.raises(UnknownGoalError):
        money.store._get(2, goal.id)
    with pytest.raises(UnknownAccountError):
        money.store._create(
            2, "Car", "buy_car", 10, sources=[GoalSource("percent", 1, account_id=money.account)]
        )


def test_goals_are_reordered_as_a_whole(money: SimpleNamespace) -> None:
    first, second = _add(money, "One"), _add(money, "Two")
    assert [g.id for g in money.store._order(1, [second.id, first.id])] == [second.id, first.id]
    with pytest.raises(ValidationError):
        money.store._order(1, [first.id])


def test_removing_a_pie_stops_it_funding_goals(money: SimpleNamespace) -> None:
    goal = _add(money, sources=[GoalSource("percent", 50, pie_id=money.pie)])
    money.pies.delete(money.pie)
    assert money.store._get(1, goal.id).sources == ()


def test_removing_an_accounts_pies_removes_both_kinds_of_source(money: SimpleNamespace) -> None:
    whole = _add(money, "Whole", sources=[GoalSource("percent", 50, account_id=money.account)])
    part = _add(money, "Part", sources=[GoalSource("percent", 50, pie_id=money.pie)])
    money.pies.delete_for_account(money.account)
    assert money.store._get(1, whole.id).sources == ()
    assert money.store._get(1, part.id).sources == ()


def test_a_goals_icon_is_kept_and_can_be_cleared(money: SimpleNamespace) -> None:
    goal = _add(money, icon="bs:BsHouse")
    assert goal.icon == "bs:BsHouse"
    assert money.store._change(1, goal.id, "House", "buy_home", 5000).icon is None
