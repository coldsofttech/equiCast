from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.models import GoalSource

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import SimpleNamespace

    from equicast import Valuer
    from equicast.models import Goal, GoalProgress


def _add(
    money: SimpleNamespace, source: GoalSource, target: float = 5000.0, name: str = "House"
) -> Goal:
    goal: Goal = money.store._create(1, name, "buy_home", target, sources=[source])
    return goal


def _only(money: SimpleNamespace, valuer: Callable[[], Valuer]) -> GoalProgress:
    progress: GoalProgress
    (progress,) = money.store._all_progress(1, valuer())
    return progress


def test_a_percentage_share_of_an_account(
    money: SimpleNamespace, valuer: Callable[[], Valuer]
) -> None:
    _add(money, GoalSource("percent", 50, account_id=money.account), target=2000)
    progress = _only(money, valuer)
    assert (progress.current_value, progress.percent, progress.remaining) == (500, 25, 1500)


def test_a_fixed_share_is_capped_at_what_is_there(
    money: SimpleNamespace, valuer: Callable[[], Valuer]
) -> None:
    _add(money, GoalSource("amount", 9999, account_id=money.account))
    assert _only(money, valuer).current_value == 1000


def test_a_foreign_holding_is_counted_in_the_users_currency(
    money: SimpleNamespace, valuer: Callable[[], Valuer]
) -> None:
    _add(money, GoalSource("percent", 100, account_id=money.account))
    money.holdings.add(money.account, "USD", "U", "NYSE", "EQUITY", "", 10, 4)
    assert _only(money, valuer).current_value == 1050


def test_shares_past_the_whole_are_reported(
    money: SimpleNamespace, valuer: Callable[[], Valuer]
) -> None:
    for name in ("One", "Two"):
        _add(money, GoalSource("percent", 60, account_id=money.account), name=name)
    progress = money.store._all_progress(1, valuer())
    assert all(item.over_allocated for item in progress)


def test_reaching_the_target_marks_the_goal_achieved(
    money: SimpleNamespace, valuer: Callable[[], Valuer]
) -> None:
    _add(money, GoalSource("percent", 100, account_id=money.account), target=900)
    progress = _only(money, valuer)
    assert (progress.goal.status, progress.over) == ("achieved", 100)
    assert progress.goal.achieved_at


def test_an_unpriced_holding_still_counts_at_cost(
    money: SimpleNamespace, valuer: Callable[[], Valuer], prices: dict[str, tuple[float, str]]
) -> None:
    del prices["AAA"]
    _add(money, GoalSource("percent", 100, account_id=money.account), target=800)
    progress = _only(money, valuer)
    assert (progress.goal.status, progress.unpriced_count) == ("achieved", 1)


def test_a_reopened_goal_waits_to_fall_below_its_target(
    money: SimpleNamespace, valuer: Callable[[], Valuer], prices: dict[str, tuple[float, str]]
) -> None:
    goal = _add(money, GoalSource("percent", 100, account_id=money.account), target=900)
    _only(money, valuer)
    money.store._reopen(1, goal.id)
    assert _only(money, valuer).goal.status == "active"
    prices["AAA"] = (8.0, "GBP")
    assert _only(money, valuer).goal.status == "active"
    prices["AAA"] = (10.0, "GBP")
    assert _only(money, valuer).goal.status == "achieved"


def test_a_new_target_judges_an_achieved_goal_afresh(
    money: SimpleNamespace, valuer: Callable[[], Valuer]
) -> None:
    goal = _add(money, GoalSource("percent", 100, account_id=money.account), target=900)
    _only(money, valuer)
    changed = money.store._change(1, goal.id, "House", "buy_home", 2000)
    assert (changed.status, changed.achieved_at) == ("active", None)
