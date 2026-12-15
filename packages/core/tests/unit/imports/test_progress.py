"""A preview says how far its exchange rate and ticker lookups are."""

from __future__ import annotations

from pathlib import Path

import pytest

from equicast._imports._store import _ImportStore
from equicast._security import _passwords as password_module
from equicast.accounts._store import _AccountStore
from equicast.users._store._store import _UserStore

CSV = (
    b"Action,Time (UTC),ISIN,Ticker,ID,No. of shares,Price / share,Currency (Price / share),"
    b"Exchange rate\n"
    b"Market buy,2025-04-22 09:00:00,US0378331005,AAPL,1,1,200,USD,\n"
    b"Market buy,2025-04-23 09:00:00,US0378331005,AAPL,2,1,200,USD,\n"
    b"Market buy,2025-04-23 10:00:00,US5949181045,MSFT,3,1,400,USD,\n"
)


def test_each_lookup_is_reported_before_it_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)
    path = tmp_path / "imports.db"
    user = _UserStore(path).register("alice", "correct horse").id
    account = _AccountStore(path).create(user, "My ISA", "ISA").id
    seen: list[tuple[str, int, int]] = []

    _ImportStore(path).preview(
        user,
        account,
        "trading212",
        CSV,
        search=lambda isin: [],
        rate_on=lambda currency, default, day: 0.8,
        progress=lambda *step: seen.append(step),
    )

    assert seen == [("rates", 0, 2), ("rates", 1, 2), ("tickers", 0, 2), ("tickers", 1, 2)]
