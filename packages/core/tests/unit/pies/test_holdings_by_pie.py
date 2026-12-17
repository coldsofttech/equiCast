from __future__ import annotations

from pathlib import Path

import pytest

from equicast._security import _passwords as password_module
from equicast.accounts._store import _AccountStore
from equicast.errors import UnknownAccountError
from equicast.pies._store._store import _PieStore
from equicast.users._store._store import _UserStore


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


def _world(path: Path) -> tuple[_PieStore, int, int]:
    users = _UserStore(path)
    user = users.register("alice", "correct horse").id
    account = _AccountStore(path).create(user, "ISA", "ISA").id
    return _PieStore(path), user, account


def test_holdings_by_pie_matches_one_call_per_pie(tmp_path: Path) -> None:
    store, user, account = _world(tmp_path / "db.sqlite")
    tech = store.add(user, account, "Tech").id
    bonds = store.add(user, account, "Bonds").id
    empty = store.add(user, account, "Empty").id
    store.replace_holdings(user, account, tech, [("AAPL", 60.0), ("MSFT", 40.0)])
    store.replace_holdings(user, account, bonds, [("BND", 100.0)])

    batched = store.holdings_by_pie(user, account)

    assert set(batched) == {tech, bonds, empty}
    assert batched[empty] == []
    for pie_id in (tech, bonds):
        assert batched[pie_id] == store.holdings(user, account, pie_id)


def test_holdings_by_pie_refuses_another_users_account(tmp_path: Path) -> None:
    store, _, account = _world(tmp_path / "db.sqlite")
    other = _UserStore(tmp_path / "db.sqlite").register("bob", "correct horse").id

    with pytest.raises(UnknownAccountError):
        store.holdings_by_pie(other, account)
