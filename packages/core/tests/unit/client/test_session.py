"""EquiCast opens the database once and logs users in to sessions that need no user id."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from equicast import EquiCast, InvalidCredentialsError, NotLoggedInError

if TYPE_CHECKING:
    from pathlib import Path

PASSWORD = "a long password"


@pytest.fixture
def ec(tmp_path: Path) -> EquiCast:
    return EquiCast(tmp_path / "equicast.db")


def test_login_returns_a_session_for_the_user(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    assert session.user.username == "alice"


def test_wrong_password_is_refused(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    with pytest.raises(InvalidCredentialsError):
        ec.login("alice", "not the password")


def test_accounts_and_holdings_need_no_user_id(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    isa = session.accounts.create("My ISA", "ISA")
    session.holdings.add(isa.id, "MSFT", quantity=3, average_price=410.0)
    assert [a.name for a in session.accounts.list()] == ["My ISA"]
    assert [h.ticker for h in session.holdings.list(isa.id)] == ["MSFT"]


def test_pies_and_transactions_are_scoped_to_the_user(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    isa = session.accounts.create("My ISA", "ISA")
    pie = session.pies.add(isa.id, "Core")
    assert [p.id for p in session.pies.list(isa.id)] == [pie.id]
    session.holdings.add(isa.id, "MSFT")
    session.transactions.add(isa.id, "MSFT", "2024-01-02", "buy", 2, 100.0)
    assert session.transactions.for_holding(isa.id, "MSFT").total == 1


def test_sessions_of_two_users_do_not_see_each_other(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    ec.register("bob", PASSWORD)
    alice = ec.login("alice", PASSWORD)
    bob = ec.login("bob", PASSWORD)
    alice.accounts.create("My ISA", "ISA")
    assert bob.accounts.list() == []


def test_logged_out_session_refuses_every_call(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    session.logout()
    with pytest.raises(NotLoggedInError):
        session.accounts.list()
    with pytest.raises(NotLoggedInError):
        session.holdings.list(1)


def test_deleting_the_user_ends_the_session(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    session.profile.delete(PASSWORD)
    with pytest.raises(NotLoggedInError):
        session.accounts.list()
    with pytest.raises(InvalidCredentialsError):
        ec.login("alice", PASSWORD)
