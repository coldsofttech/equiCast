from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from equicast.errors import UnknownGoalError
from equicast.models import GoalSource

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import SimpleNamespace

    from equicast import Valuer


def test_one_goal_matches_the_same_goal_among_all(
    money: SimpleNamespace, valuer: Callable[[], Valuer]
) -> None:
    source = GoalSource("percent", 50, account_id=money.account)
    first = money.store._create(1, "House", "buy_home", 2000.0, sources=[source])
    money.store._create(1, "Car", "buy_home", 9000.0, sources=[source])

    every = {p.goal.id: p for p in money.store._all_progress(1, valuer())}
    one = money.store._goal_progress(1, first.id, valuer())

    assert one == every[first.id]


def test_an_unknown_goal_is_refused(money: SimpleNamespace, valuer: Callable[[], Valuer]) -> None:
    with pytest.raises(UnknownGoalError):
        money.store._goal_progress(1, 999, valuer())
