"""A user's accounts, holdings and pies kept together in one database file."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from equicast import (
    AccountExistsError,
    HoldingExistsError,
    PieExistsError,
    UnknownAccountError,
    ValidationError,
)
from equicast.accounts._store import _AccountStore
from equicast.holdings._store import _HoldingStore
from equicast.pies._store._store import _PieStore
from equicast.users._store._store import _UserStore


class App:
    """What an application builds: every store on the same file."""

    def __init__(self, path: Path) -> None:
        self.users = _UserStore(path)
        self.accounts = _AccountStore(path)
        self.holdings = _HoldingStore(path)
        self.pies = _PieStore(path)


@pytest.fixture
def app(db_path: Path) -> App:
    return App(db_path)


def test_a_portfolio_is_built_up_and_read_back(app: App) -> None:
    user = app.users.register("alice", "correct horse")
    isa = app.accounts.create(user.id, "My ISA", "ISA", "Tax free", "Vendor", "bank")
    gia = app.accounts.create(user.id, "My GIA", "GIA")
    app.holdings.add(
        user.id, isa.id, "vwrl", "Vanguard FTSE", "LSE", "ETF", quantity=10, average_price=95.5
    )
    app.holdings.add(
        user.id, isa.id, "aapl", "Apple", "NMS", "Equity", quantity=2.5, average_price=150
    )
    app.holdings.add(user.id, gia.id, "aapl", quantity=1)
    app.pies.add(user.id, isa.id, "Core", "Long term", "rocket")
    app.pies.add(user.id, gia.id, "Core")

    assert [a.name for a in app.accounts.for_user(user.id)] == ["My ISA", "My GIA"]
    assert [(h.ticker, h.quantity) for h in app.holdings.for_account(user.id, isa.id)] == [
        ("VWRL", 10),
        ("AAPL", 2.5),
    ]
    assert [h.ticker for h in app.holdings.for_account(user.id, gia.id)] == ["AAPL"]
    assert [p.name for p in app.pies.for_account(user.id, isa.id)] == ["Core"]
    assert [p.name for p in app.pies.for_account(user.id, gia.id)] == ["Core"]


def test_everything_survives_a_restart(db_path: Path) -> None:
    first = App(db_path)
    user = first.users.register("alice", "correct horse")
    account = first.accounts.create(user.id, "My ISA", "ISA")
    holding = first.holdings.add(user.id, account.id, "AAPL", quantity=3)
    pie = first.pies.add(user.id, account.id, "Core")

    second = App(db_path)
    assert second.users.authenticate("alice", "correct horse") == user
    assert second.accounts.get(user.id, account.id) == account
    assert second.holdings.for_account(user.id, account.id) == [holding]
    assert second.pies.for_account(user.id, account.id) == [pie]


def test_users_cannot_see_or_touch_each_others_data(app: App) -> None:
    alice = app.users.register("alice", "correct horse")
    bob = app.users.register("bob", "correct horse")
    account = app.accounts.create(alice.id, "My ISA", "ISA")
    app.holdings.add(alice.id, account.id, "AAPL")
    app.pies.add(alice.id, account.id, "Core")

    assert app.accounts.for_user(bob.id) == []
    with pytest.raises(UnknownAccountError):
        app.accounts.get(bob.id, account.id)
    with pytest.raises(UnknownAccountError):
        app.accounts.update(bob.id, account.id, "Hijacked", "ISA")
    with pytest.raises(UnknownAccountError):
        app.accounts.delete(bob.id, account.id)
    with pytest.raises(UnknownAccountError):
        app.holdings.for_account(bob.id, account.id)
    with pytest.raises(UnknownAccountError):
        app.holdings.add(bob.id, account.id, "MSFT")
    with pytest.raises(UnknownAccountError):
        app.pies.for_account(bob.id, account.id)
    assert app.accounts.get(alice.id, account.id).name == "My ISA"
    assert len(app.holdings.for_account(alice.id, account.id)) == 1


def test_two_users_may_use_the_same_names(app: App) -> None:
    alice = app.users.register("alice", "correct horse")
    bob = app.users.register("bob", "correct horse")
    for user in (alice, bob):
        account = app.accounts.create(user.id, "My ISA", "ISA")
        app.holdings.add(user.id, account.id, "AAPL")
        app.pies.add(user.id, account.id, "Core")
    assert len(app.accounts.for_user(alice.id)) == len(app.accounts.for_user(bob.id)) == 1


def test_names_are_unique_within_their_scope(app: App) -> None:
    user = app.users.register("alice", "correct horse")
    isa = app.accounts.create(user.id, "My ISA", "ISA")
    gia = app.accounts.create(user.id, "My GIA", "GIA")
    app.holdings.add(user.id, isa.id, "AAPL")
    app.pies.add(user.id, isa.id, "Core")

    with pytest.raises(AccountExistsError):
        app.accounts.create(user.id, "my isa", "GIA")
    with pytest.raises(AccountExistsError):
        app.accounts.update(user.id, gia.id, "MY ISA", "GIA")
    with pytest.raises(HoldingExistsError):
        app.holdings.add(user.id, isa.id, " aapl ")
    with pytest.raises(PieExistsError):
        app.pies.add(user.id, isa.id, "CORE")
    # the same ticker and pie name in another account is fine
    app.holdings.add(user.id, gia.id, "AAPL")
    app.pies.add(user.id, gia.id, "Core")


def test_deleting_an_account_removes_what_it_held_and_nothing_else(app: App) -> None:
    user = app.users.register("alice", "correct horse")
    gone = app.accounts.create(user.id, "Gone", "ISA")
    kept = app.accounts.create(user.id, "Kept", "GIA")
    for account in (gone, kept):
        app.holdings.add(user.id, account.id, "AAPL")
        app.pies.add(user.id, account.id, "Core")

    app.accounts.delete(user.id, gone.id)

    assert [a.name for a in app.accounts.for_user(user.id)] == ["Kept"]
    assert len(app.holdings.for_account(user.id, kept.id)) == 1
    assert len(app.pies.for_account(user.id, kept.id)) == 1
    with pytest.raises(UnknownAccountError):
        app.holdings.for_account(user.id, gone.id)
    # the name is free again, and starts empty
    again = app.accounts.create(user.id, "Gone", "ISA")
    assert app.holdings.for_account(user.id, again.id) == []
    assert app.pies.for_account(user.id, again.id) == []


def test_deleting_the_user_removes_their_accounts(app: App) -> None:
    alice = app.users.register("alice", "correct horse")
    bob = app.users.register("bob", "correct horse")
    app.accounts.create(alice.id, "My ISA", "ISA")
    app.accounts.create(bob.id, "Bob ISA", "ISA")
    app.users.delete_account(alice.id, "correct horse")
    assert app.accounts.for_user(alice.id) == []
    assert [a.name for a in app.accounts.for_user(bob.id)] == ["Bob ISA"]


def test_an_account_can_be_changed_after_it_has_holdings(app: App) -> None:
    user = app.users.register("alice", "correct horse")
    account = app.accounts.create(user.id, "My ISA", "ISA")
    app.holdings.add(user.id, account.id, "AAPL", quantity=1)
    renamed = app.accounts.update(user.id, account.id, "Renamed", "GIA", "now a GIA")
    assert (renamed.id, renamed.name, renamed.account_type) == (account.id, "Renamed", "GIA")
    assert len(app.holdings.for_account(user.id, account.id)) == 1


def test_a_rejected_change_leaves_everything_as_it_was(app: App) -> None:
    user = app.users.register("alice", "correct horse")
    account = app.accounts.create(user.id, "My ISA", "ISA")
    app.holdings.add(user.id, account.id, "AAPL", quantity=1)
    with pytest.raises(ValidationError):
        app.holdings.add(user.id, account.id, "MSFT", quantity=-1)
    with pytest.raises(ValidationError):
        app.accounts.update(user.id, account.id, "", "ISA")
    with pytest.raises(ValidationError):
        app.pies.add(user.id, account.id, "x" * 101)
    assert [h.ticker for h in app.holdings.for_account(user.id, account.id)] == ["AAPL"]
    assert app.accounts.get(user.id, account.id).name == "My ISA"
    assert app.pies.for_account(user.id, account.id) == []


def test_several_threads_can_write_to_one_database(app: App) -> None:
    user = app.users.register("alice", "correct horse")
    account = app.accounts.create(user.id, "My ISA", "ISA")
    errors: list[Exception] = []

    def add(index: int) -> None:
        try:
            app.holdings.add(user.id, account.id, f"T{index}", quantity=index)
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=add, args=(i,)) for i in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert sorted(h.ticker for h in app.holdings.for_account(user.id, account.id)) == sorted(
        f"T{i}" for i in range(20)
    )
