"""Flagging the holdings of an account that the market has no usable data for."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

import pytest

from equicast._holdings import _HoldingStore
from equicast._security import _passwords as password_module
from equicast.accounts._store import _AccountStore
from equicast.errors import UnknownAccountError
from equicast.market import PriceBar
from equicast.users._store._store import _UserStore

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class _Market:
    """Answers history from ``bars`` and records the symbols asked for."""

    def __init__(self, bars: dict[str, list[PriceBar]]) -> None:
        self.bars = bars
        self.asked: list[str] = []

    def history(self, symbol: str) -> list[PriceBar]:
        self.asked.append(symbol)
        return self.bars.get(symbol, [])


def _bar(days_ago: int) -> PriceBar:
    return PriceBar(date.today() - timedelta(days=days_ago), 1, 1, 1, 1, 1)


@pytest.fixture
def setup(tmp_path: Path) -> tuple[_HoldingStore, int, int]:
    path = tmp_path / "delisted.db"
    user = _UserStore(path).register("alice", "correct horse").id
    account = _AccountStore(path).create(user, "ISA", "ISA").id
    store = _HoldingStore(path)
    for ticker in ("AAPL", "EA", "RNO.L"):
        store.add(user, account, ticker, "", "", "", "", 1.0, 10.0)
    return store, user, account


def test_holdings_without_usable_data_are_flagged(setup: tuple[_HoldingStore, int, int]) -> None:
    store, user, account = setup
    market = _Market({"AAPL": [_bar(1)], "EA": [_bar(130)]})
    assert store.refresh_delisted(user, account, market.history) == ["EA", "RNO.L"]
    flags = {h.ticker: h.delisted for h in store.for_account(user, account)}
    assert flags == {"AAPL": False, "EA": True, "RNO.L": True}


def test_a_holding_checked_today_is_not_checked_again(
    setup: tuple[_HoldingStore, int, int],
) -> None:
    store, user, account = setup
    market = _Market({})
    store.refresh_delisted(user, account, market.history)
    market.asked.clear()
    store.refresh_delisted(user, account, market.history, ["AAPL"])
    assert market.asked == []


def test_a_failed_lookup_changes_nothing(setup: tuple[_HoldingStore, int, int]) -> None:
    from equicast.errors import MarketDataError

    store, user, account = setup

    def fail(_: str) -> list[PriceBar]:
        raise MarketDataError("down")

    assert store.refresh_delisted(user, account, fail) == []
    assert all(not h.delisted_checked for h in store.for_account(user, account))


def test_an_unknown_account_is_refused(setup: tuple[_HoldingStore, int, int]) -> None:
    store, user, _ = setup
    with pytest.raises(UnknownAccountError):
        store.refresh_delisted(user, 999, _Market({}).history)


def test_symbols_are_checked_without_saving_anything(
    setup: tuple[_HoldingStore, int, int],
) -> None:
    store, user, account = setup
    market = _Market({"AAPL": [_bar(1)]})
    assert store.delisted(market.history, ["aapl", "rno.l"]) == {"RNO.L"}
    assert not any(h.delisted_checked for h in store.for_account(user, account))
