"""Valuations read the market database before the live cache or the vendor."""

import pytest
from equicast.market import Quote

from equicast_api import _market_sync
from equicast_api._routers._v1._users._accounts import _valuation


def test_stored_price_is_used_without_the_vendor(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        _market_sync,
        "stored_quotes",
        lambda symbols: {
            s.upper(): (Quote(12.5, 12.0, "USD"), "2026-12-17T10:00:00+00:00") for s in symbols
        },
    )
    assert _valuation._stored("aapl") == (12.5, "USD")


def test_unknown_symbol_has_no_stored_price() -> None:
    assert _valuation._stored("NOPE") is None
