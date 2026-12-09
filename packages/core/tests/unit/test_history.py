"""Tests for the account and pie position history."""

from __future__ import annotations

from pathlib import Path

import pytest

from equicast._security import _passwords as password_module
from equicast.accounts._history import AccountHistory, _at, _merge_steps
from equicast.accounts._store import _AccountStore
from equicast.errors import UnknownAccountError, UnknownPieError
from equicast.pies._history import PieHistory, _rebase
from equicast.pies._store._store import _PieStore
from equicast.pies._value_series import Step
from equicast.users._store._store import _UserStore


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


@pytest.fixture
def ids(tmp_path: Path) -> tuple[Path, int, int, int]:
    path = tmp_path / "h.db"
    user = _UserStore(path).register("alice", "correct horse").id
    account = _AccountStore(path).create(user, "ISA", "ISA").id
    pie = _PieStore(path).add(user, account, "Growth").id
    return path, user, account, pie


def test_pie_history_is_empty_for_a_pie_without_trades(ids: tuple[Path, int, int, int]) -> None:
    path, user, account, pie = ids
    history = PieHistory(path)

    assert history.steps(user, account, pie) == {}
    assert history.realised(user, account, pie) == 0.0


def test_pie_history_rejects_unknown_account_and_pie(ids: tuple[Path, int, int, int]) -> None:
    path, user, account, pie = ids
    history = PieHistory(path)

    with pytest.raises(UnknownAccountError):
        history.steps(user, account + 99, pie)
    with pytest.raises(UnknownPieError):
        history.realised(user, account, pie + 99)


def test_account_history_is_empty_and_rejects_unknown_account(
    ids: tuple[Path, int, int, int],
) -> None:
    path, user, account, _ = ids
    history = AccountHistory(path)

    assert history.steps(user, account) == {}
    assert history.realised(user, account) == 0.0
    with pytest.raises(UnknownAccountError):
        history.steps(user, account + 99)
    with pytest.raises(UnknownAccountError):
        history.realised(user, account + 99)


def test_rebase_carries_the_opening_balance_forward() -> None:
    result = _rebase([Step("1970", 5, 50), Step("2024", 2, 30)])

    assert result == [Step("1970", 5, 50), Step("2024", 7, 80)]


def test_merge_steps_sums_a_symbol_held_in_two_places() -> None:
    merged = _merge_steps(
        [{"A": [Step("d1", 1, 10)]}, {"A": [Step("d2", 2, 30)], "B": [Step("d1", 1, 1)]}]
    )

    assert merged["A"] == [Step("d1", 1, 10), Step("d2", 3, 40)]
    assert merged["B"] == [Step("d1", 1, 1)]


def test_at_returns_none_before_any_trade() -> None:
    assert _at([Step("d2", 1, 1)], "d1") is None
