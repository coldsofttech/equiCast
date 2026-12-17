"""Flagging the holdings of an account that the market has no usable data for."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

import pytest

from equicast._security import _passwords as password_module
from equicast.accounts._store import _AccountStore
from equicast.errors import UnknownAccountError
from equicast.holdings._store import _HoldingStore
from equicast.market import PriceBar, Snapshot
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


def _snap(symbol: str, days_ago: int | None, price: float | None = 10.0) -> Snapshot:
    import time

    when = None if days_ago is None else time.time() - days_ago * 86400
    return Snapshot(symbol, price=price, price_time=when)


def test_holdings_with_a_recent_price_are_cleared_without_a_history_lookup(
    setup: tuple[_HoldingStore, int, int],
) -> None:
    store, user, account = setup
    market = _Market({"EA": [_bar(130)]})
    batches: list[list[str]] = []

    def snapshots(symbols: list[str]) -> list[Snapshot]:
        batches.append(symbols)
        return [_snap("AAPL", 1), _snap("EA", 130)]  # EA's last trade is long ago

    flagged = store.refresh_delisted(user, account, market.history, snapshots=snapshots)
    assert flagged == ["EA", "RNO.L"]
    assert sorted(market.asked) == ["EA", "RNO.L"]  # only the ones without a recent price
    assert len(batches) == 1


def test_a_price_that_cannot_be_dated_or_is_zero_is_checked_from_history(
    setup: tuple[_HoldingStore, int, int],
) -> None:
    store, user, account = setup
    market = _Market({"AAPL": [_bar(1)], "EA": [_bar(1)], "RNO.L": [_bar(1)]})
    found = [_snap("AAPL", None), _snap("EA", 1, price=0.0), _snap("RNO.L", 1, price=None)]
    store.refresh_delisted(user, account, market.history, snapshots=lambda _: found)
    assert sorted(market.asked) == ["AAPL", "EA", "RNO.L"]


def test_a_failed_batch_falls_back_to_the_history_check(
    setup: tuple[_HoldingStore, int, int],
) -> None:
    store, user, account = setup
    market = _Market({"AAPL": [_bar(1)]})

    def down(_: list[str]) -> list[Snapshot]:
        raise RuntimeError("down")

    store.refresh_delisted(user, account, market.history, snapshots=down)
    assert sorted(market.asked) == ["AAPL", "EA", "RNO.L"]


def test_symbols_are_asked_in_batches(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast.holdings import _delisting

    monkeypatch.setattr(_delisting, "_BATCH", 2)
    asked: list[list[str]] = []

    def snapshots(symbols: list[str]) -> list[Snapshot]:
        asked.append(symbols)
        return [_snap(s, 1) for s in symbols]

    live = _delisting._live(snapshots, ["a", "B", "c"], date.today())
    assert asked == [["A", "B"], ["C"]]
    assert live == {"A", "B", "C"}


def test_holdings_without_a_name_are_filled_in(setup: tuple[_HoldingStore, int, int]) -> None:
    from equicast.holdings._details import _fill_details

    store, user, account = setup
    asked: list[str] = []

    def describe(ticker: str) -> tuple[str, str, str, str] | None:
        asked.append(ticker)
        if ticker == "EA":
            raise RuntimeError("down")
        return (f"{ticker} Inc", "NMS", "EQUITY", "https://x.test") if ticker == "AAPL" else None

    assert _fill_details(store, user, account, describe) == 1
    named = {h.ticker: (h.name, h.website) for h in store.for_account(user, account)}
    assert named["AAPL"] == ("AAPL Inc", "https://x.test")
    assert named["EA"] == ("", "")
    assert named["RNO.L"] == ("", "")
    asked.clear()
    assert _fill_details(store, user, account, describe) == 0
    assert "AAPL" not in asked  # one that has a name is not asked again


def test_filling_in_never_replaces_a_name(setup: tuple[_HoldingStore, int, int]) -> None:
    from equicast.holdings._details import _fill_details

    store, user, account = setup
    _fill_details(store, user, account, lambda t: ("First", "", "", ""))
    store._holdings.set_details(account, "AAPL", "Second", "", "", "")
    assert {h.name for h in store.for_account(user, account)} == {"First"}
