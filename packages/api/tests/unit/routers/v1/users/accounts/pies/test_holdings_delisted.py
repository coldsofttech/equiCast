"""Flagging a pie's holdings the market has no usable data for."""

from types import SimpleNamespace
from typing import TYPE_CHECKING

from .test_holdings import Ids, allocate, hold, ids, move, pie_url  # noqa: F401

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


def test_an_unpriced_symbol_with_no_history_is_flagged(client: TestClient, ids: Ids) -> None:  # noqa: F811
    allocate(client, ids, ("RNO.L", 100))
    item = client.get(pie_url(ids, "/holdings")).json()[0]
    assert item["delisted"] is True


def test_a_priced_symbol_is_not_looked_up(client: TestClient, ids: Ids, market) -> None:  # type: ignore[no-untyped-def]  # noqa: F811
    market.results["quote"] = SimpleNamespace(price=7.0, currency="")
    allocate(client, ids, ("AAPL", 100))
    hold(client, ids, "AAPL", 2)
    assert move(client, ids, "import", "AAPL", 100).status_code == 200
    market.calls.clear()
    item = client.get(pie_url(ids, "/holdings")).json()[0]
    assert item["price"] == 7.0
    assert item["delisted"] is False
    assert market.called("history") == []
