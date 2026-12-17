from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from equicast import EquiCast
from fastapi.testclient import TestClient

from equicast_api import _market_sync

Ids = tuple[int, int, int]


@pytest.fixture
def ids(client: TestClient, make_user, equicast: EquiCast) -> Ids:  # type: ignore[no-untyped-def]
    user = make_user()
    base = "/api/v1/users/me/accounts"
    account = client.post(base, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{base}/{account['id']}/pies", json={"name": "Tech"}).json()
    session = equicast.login("alice", "correct horse")
    found = (int(user.id), int(account["id"]), int(pie["id"]))
    session.transactions.add(found[1], "AAPL", "2026-01-02", "BUY", 2, 10, None, found[2])
    return found


def url(ids: Ids, suffix: str = "") -> str:
    return f"/api/v1/users/me/accounts/{ids[1]}/pies/{ids[2]}/value-history{suffix}"


@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> None:
    """AAPL's price, bars and bar times are in the market database; nothing else is."""
    time = datetime(2026, 1, 5, 15, 0, tzinfo=UTC).isoformat()

    def closes(symbols: list[str], interval: str | None = None) -> dict[str, Any]:
        series = (
            ([time], [8.0])
            if interval
            else (["2026-01-01", "2026-01-02", "2026-01-03"], [5.0, 6.0, 7.0])
        )
        return {s.upper(): series for s in symbols if s.upper() == "AAPL"}

    quote = SimpleNamespace(price=7.0, currency="GBP")
    monkeypatch.setattr(
        _market_sync,
        "stored_quotes",
        lambda symbols: {s.upper(): (quote, None) for s in symbols if s.upper() == "AAPL"},
    )
    monkeypatch.setattr(_market_sync, "stored_closes", closes)


def test_the_daily_value_is_the_position_at_each_close(
    client: TestClient, ids: Ids, stored: None
) -> None:
    body = client.get(url(ids)).json()
    assert body["dates"] == ["2026-01-02", "2026-01-03"]
    assert body["close"] == [12, 14]
    assert body["invested"] == [20, 20]
    assert body["unpriced_count"] == 0


def test_a_missing_pie_is_404(client: TestClient, ids: Ids) -> None:
    other = (ids[0], ids[1], ids[2] + 99)
    assert client.get(url(other)).status_code == 404


def test_a_symbol_with_nothing_stored_is_counted_not_fetched(
    client: TestClient, ids: Ids, market: Any
) -> None:
    body = client.get(url(ids)).json()
    assert body["dates"] == []
    assert body["unpriced_count"] == 1
    assert market.called("history") == []


def test_intraday_values_use_the_stored_bar_times(
    client: TestClient, ids: Ids, stored: None
) -> None:
    body = client.get(url(ids, "/intraday?interval=5m")).json()
    assert body["times"] == [datetime(2026, 1, 5, 15, 0, tzinfo=UTC).isoformat()]
    assert body["close"] == [16]
    assert body["invested"] == [20]
    assert body["unpriced_count"] == 0
