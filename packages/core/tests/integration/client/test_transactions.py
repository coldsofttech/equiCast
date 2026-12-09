"""Recording, editing and deleting trades through a logged-in session."""

from __future__ import annotations

from typing import Any

import pytest

from equicast import NotFoundError, UnknownAccountError, ValidationError


@pytest.fixture
def account_id(session: Any) -> int:
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", "Apple", "NMS", "Equity")
    return int(account.id)


def test_a_buy_and_a_sell_are_listed_with_their_running_balance(
    session: Any, account_id: int
) -> None:
    session.transactions.add(account_id, "AAPL", "2024-01-10", "buy", 10, 100)
    session.transactions.add(account_id, "AAPL", "2024-02-10", "sell", 4, 120)

    page = session.transactions.for_holding(account_id, "AAPL", ascending=True)

    assert page.total == 2
    assert [(t.side, t.quantity, t.balance) for t in page.items] == [
        ("BUY", 10, 10),
        ("SELL", 4, 6),
    ]
    assert page.items[1].realised == pytest.approx(80)


def test_filtering_sorting_and_paging(session: Any, account_id: int) -> None:
    for day, side in (("2024-01-01", "buy"), ("2024-01-02", "buy"), ("2024-01-03", "sell")):
        session.transactions.add(account_id, "AAPL", day, side, 1, 100)

    sells = session.transactions.for_holding(account_id, "AAPL", side="SELL")
    newest = session.transactions.for_holding(account_id, "AAPL", size=2)
    second = session.transactions.for_holding(account_id, "AAPL", page=2, size=2)

    assert sells.total == 1
    assert [t.trade_date for t in newest.items] == ["2024-01-03", "2024-01-02"]
    assert [t.trade_date for t in second.items] == ["2024-01-01"]
    assert newest.total == second.total == 3


def test_an_edit_keeps_the_original_values(session: Any, account_id: int) -> None:
    trade_id = session.transactions.add(account_id, "AAPL", "2024-01-10", "buy", 10, 100)

    session.transactions.update(account_id, "AAPL", trade_id, "2024-01-11", "buy", 12, 101)

    (trade,) = session.transactions.for_holding(account_id, "AAPL").items
    assert (trade.trade_date, trade.quantity, trade.price) == ("2024-01-11", 12, 101)
    assert trade.edited_at is not None
    assert trade.original is not None


def test_deleting_a_trade_removes_it(session: Any, account_id: int) -> None:
    trade_id = session.transactions.add(account_id, "AAPL", "2024-01-10", "buy", 10, 100)

    session.transactions.delete(account_id, "AAPL", trade_id)

    assert session.transactions.for_holding(account_id, "AAPL").total == 0
    with pytest.raises(NotFoundError):
        session.transactions.delete(account_id, "AAPL", trade_id)


def test_a_sell_cannot_exceed_the_shares_held(session: Any, account_id: int) -> None:
    session.transactions.add(account_id, "AAPL", "2024-01-10", "buy", 5, 100)

    with pytest.raises(ValidationError):
        session.transactions.add(account_id, "AAPL", "2024-02-10", "sell", 6, 100)


def test_deleting_a_buy_that_a_later_sell_depends_on_is_refused(
    session: Any, account_id: int
) -> None:
    buy = session.transactions.add(account_id, "AAPL", "2024-01-10", "buy", 5, 100)
    session.transactions.add(account_id, "AAPL", "2024-02-10", "sell", 5, 100)

    with pytest.raises(ValidationError):
        session.transactions.delete(account_id, "AAPL", buy)


@pytest.mark.parametrize(
    ("date", "side", "quantity", "price"),
    [
        ("10/01/2024", "buy", 1, 1),
        ("2999-01-01", "buy", 1, 1),
        ("2024-01-10", "hold", 1, 1),
        ("2024-01-10", "buy", 0, 1),
        ("2024-01-10", "buy", 1, -1),
    ],
)
def test_invalid_trades_are_refused(
    session: Any, account_id: int, date: str, side: str, quantity: float, price: float
) -> None:
    with pytest.raises(ValidationError):
        session.transactions.add(account_id, "AAPL", date, side, quantity, price)


def test_trades_in_a_pie_are_listed_by_scope(session: Any, account_id: int) -> None:
    pie = session.pies.add(account_id, "Core")
    session.transactions.add(account_id, "AAPL", "2024-01-10", "buy", 2, 100)
    session.transactions.add(account_id, "AAPL", "2024-01-11", "buy", 3, 100, pie_id=pie.id)

    everything = session.transactions.for_scope(account_id)
    in_pie = session.transactions.for_scope(account_id, pie.id)

    assert everything.total == 2
    assert [(t.quantity, t.pie_name) for t in in_pie.items] == [(3, "Core")]
    with pytest.raises(NotFoundError):
        session.transactions.for_scope(account_id, 9999)


def test_another_users_account_is_out_of_reach(client: Any, session: Any, account_id: int) -> None:
    client.register("bob", "battery staple")
    bob = client.login("bob", "battery staple")

    with pytest.raises(UnknownAccountError):
        bob.transactions.add(account_id, "AAPL", "2024-01-10", "buy", 1, 1)
    with pytest.raises(UnknownAccountError):
        bob.transactions.for_holding(account_id, "AAPL")
