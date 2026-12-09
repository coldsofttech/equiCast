"""Settings that outlive a session, pies that move shares, and the public names."""

from __future__ import annotations

from importlib import import_module
from typing import Any

import pytest

import equicast
from equicast import (
    GeneralSettings,
    MarketSettings,
    NotLoggedInError,
    PieHoldingInUseError,
    PieNotEmptyError,
    UnknownHoldingError,
    UnknownPieError,
    ValidationError,
)
from equicast._exports import _EXPORTS


def test_settings_are_kept_for_the_next_login(client: Any, session: Any) -> None:
    user = session.profile.update_settings(
        GeneralSettings(currency="USD"), MarketSettings(news_days=7, live_refresh_minutes=1)
    )

    assert (user.currency, user.news_days) == ("USD", 7)
    assert session.user.currency == "USD"
    again = client.login("alice", "correct horse")
    assert (again.user.currency, again.user.news_days, again.user.live_refresh_minutes) == (
        "USD",
        7,
        1,
    )
    assert again.profile.currency() == "USD"


def test_settings_are_per_user(client: Any, session: Any) -> None:
    session.profile.update_settings(GeneralSettings(currency="EUR"), MarketSettings())
    client.register("bob", "battery staple")

    assert client.login("bob", "battery staple").user.currency == "GBP"


def test_unsupported_settings_are_refused(session: Any) -> None:
    with pytest.raises(ValidationError):
        session.profile.update_settings(GeneralSettings(currency="XXX"), MarketSettings())


def test_a_logged_out_session_is_closed(session: Any) -> None:
    session.logout()

    with pytest.raises(NotLoggedInError):
        session.pies.list(1)


def test_a_pie_takes_shares_from_the_account_and_gives_them_back(session: Any) -> None:
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", quantity=10, average_price=100)
    pie = session.pies.add(account.id, "Core", "Long term", "rocket")

    moved = session.pies.import_holding(account.id, pie.id, "AAPL", 40, lambda s: 100.0)

    assert [(h.symbol, round(h.actual_pct or 0)) for h in moved] == [("AAPL", 100)]
    assert session.holdings.list(account.id)[0].quantity == pytest.approx(6)
    session.pies.export_holding(account.id, pie.id, "AAPL", 100, lambda s: 100.0)
    assert session.holdings.list(account.id)[0].quantity == pytest.approx(10)
    assert [h.quantity for h in session.pies.holdings(account.id, pie.id)] == [0]


def test_pie_moves_refuse_what_is_not_there(session: Any) -> None:
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", quantity=1, average_price=1)
    pie = session.pies.add(account.id, "Core")

    with pytest.raises(UnknownPieError):
        session.pies.import_holding(account.id, 999, "AAPL", 10)
    with pytest.raises(UnknownHoldingError):
        session.pies.import_holding(account.id, pie.id, "MSFT", 10)
    with pytest.raises(UnknownHoldingError):
        session.pies.export_holding(account.id, pie.id, "AAPL", 10)
    with pytest.raises(ValidationError):
        session.pies.import_holding(account.id, pie.id, "AAPL", 0)


def test_a_pie_that_still_holds_shares_cannot_be_deleted(session: Any) -> None:
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", quantity=10, average_price=100)
    pie = session.pies.add(account.id, "Core")
    session.pies.import_holding(account.id, pie.id, "AAPL", 50)

    with pytest.raises(PieNotEmptyError):
        session.pies.delete(account.id, pie.id)
    session.pies.export_holding(account.id, pie.id, "AAPL", 100)
    session.pies.delete(account.id, pie.id)
    assert session.pies.list(account.id) == []


def test_a_pie_holding_with_shares_cannot_be_left_out_of_a_new_allocation(session: Any) -> None:
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", quantity=10, average_price=100)
    pie = session.pies.add(account.id, "Core")
    session.pies.import_holding(account.id, pie.id, "AAPL", 50)

    with pytest.raises(PieHoldingInUseError):
        session.pies.replace_holdings(account.id, pie.id, [("MSFT", 100)])


def test_every_exported_name_resolves_from_the_package() -> None:
    for module, names in _EXPORTS.items():
        for name in (names,) if isinstance(names, str) else names:
            assert getattr(equicast, name) is getattr(import_module(module), name)
            assert name in dir(equicast)
