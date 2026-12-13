from __future__ import annotations

from typing import TYPE_CHECKING

from equicast import EquiCast

if TYPE_CHECKING:
    from pathlib import Path

PASSWORD = "a long password"


def test_each_held_ticker_is_listed_once_with_what_is_known(tmp_path: Path) -> None:
    ec = EquiCast(tmp_path / "equicast.db")
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    isa = session.accounts.create("My ISA", "ISA")
    gia = session.accounts.create("My GIA", "GIA")
    session.holdings.add(isa.id, "msft", quantity=1)
    session.holdings.add(gia.id, "MSFT", name="Microsoft", quantity=2)
    session.holdings.add(isa.id, "AAPL", quantity=1)
    session.holdings.add(isa.id, "SOLD", quantity=0)

    held = session.watchlists.holdings()

    assert [(h.symbol, h.name) for h in held] == [("AAPL", ""), ("MSFT", "Microsoft")]
    guid = session.profile.guid()
    assert guid is not None
    assert ec.held_symbols(guid) == ["AAPL", "MSFT"]


def test_other_users_holdings_are_not_listed(tmp_path: Path) -> None:
    ec = EquiCast(tmp_path / "equicast.db")
    for username in ("alice", "bob"):
        ec.register(username, PASSWORD)
    alice = ec.login("alice", PASSWORD)
    account = alice.accounts.create("My ISA", "ISA")
    alice.holdings.add(account.id, "AAPL", quantity=1)
    assert ec.login("bob", PASSWORD).watchlists.holdings() == []
