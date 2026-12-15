from typing import Any

import pytest
from equicast import Holding, Valuation
from fastapi.testclient import TestClient

from equicast_api._routers._v1._users._accounts import _holdings as module


@pytest.fixture
def ids(client: TestClient, make_user) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    user = make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return int(user.id), int(account["id"])


def url(ids: tuple[int, int]) -> str:
    return f"/api/v1/users/me/accounts/{ids[1]}/holdings"


NEW = {
    "ticker": "aapl",
    "name": "Apple Inc.",
    "exchange": "NMS",
    "instrument_type": "Equity",
    "website": "https://www.apple.com",
    "quantity": 2.5,
    "average_price": 150.25,
}


class _Valuer:
    def value(self, holding: Holding) -> Valuation:
        return Valuation(holding.quantity * holding.average_price, 250.0, 125.0)

    def base(self, holding: Holding, bought: object) -> None:
        return None


VALUER: Any = _Valuer()


def test_the_response_copies_a_holding_and_links_the_icon() -> None:
    holding = Holding(
        3, 1, "AAPL", "Apple", "NMS", "Equity", "https://www.apple.com", 2.0, 99.0, "USD"
    )
    body = module._response(holding, VALUER).model_dump()
    assert body == {
        "id": 3,
        "ticker": "AAPL",
        "name": "Apple",
        "exchange": "NMS",
        "instrument_type": "Equity",
        "icon_url": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
        "quantity": 2.0,
        "average_price": 99.0,
        "currency": "USD",
        "price": 125.0,
        "value": 250.0,
        "profit": 52.0,
        "profit_pct": 26.262626262626267,
        "base_currency": "",
        "base_price": None,
        "base_average_price": None,
        "base_cost": None,
        "base_approximate": False,
        "delisted": False,
    }


def test_a_holding_without_a_usable_website_has_no_icon_link() -> None:
    for website in ("", "localhost", "not a site"):
        assert module._response(Holding(1, 1, "X", website=website), VALUER).icon_url is None


def test_an_account_starts_without_holdings(client: TestClient, ids: tuple[int, int]) -> None:
    assert client.get(url(ids)).json() == []


def test_a_holding_is_added_with_an_upper_case_ticker(
    client: TestClient, ids: tuple[int, int]
) -> None:
    response = client.post(url(ids), json=NEW)
    assert response.status_code == 201
    body = response.json()
    assert body["ticker"] == "AAPL"
    assert (body["quantity"], body["average_price"]) == (2.5, 150.25)
    assert body["icon_url"].startswith("/api/v1/market/icon?website=")
    assert "website" not in body


def test_only_a_ticker_is_needed(client: TestClient, ids: tuple[int, int]) -> None:
    body = client.post(url(ids), json={"ticker": "MSFT"}).json()
    assert (body["quantity"], body["average_price"], body["icon_url"]) == (0, 0, None)


def test_holdings_are_listed_oldest_first(client: TestClient, ids: tuple[int, int]) -> None:
    for ticker in ("ZZZ", "AAA"):
        client.post(url(ids), json={"ticker": ticker})
    assert [h["ticker"] for h in client.get(url(ids)).json()] == ["ZZZ", "AAA"]


def test_a_duplicate_ticker_is_409(client: TestClient, ids: tuple[int, int]) -> None:
    client.post(url(ids), json=NEW)
    assert client.post(url(ids), json={"ticker": "AAPL"}).status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"ticker": ""},
        {"ticker": "   "},
        {"ticker": "T" * 21},
        {"ticker": "A", "name": "n" * 254},
        {"ticker": "A", "quantity": -1},
        {"ticker": "A", "average_price": -0.01},
        {"ticker": "A", "quantity": "many"},
        {},
    ],
)
def test_invalid_details_are_422(
    client: TestClient, ids: tuple[int, int], body: dict[str, object]
) -> None:
    assert client.post(url(ids), json=body).status_code == 422
    assert client.get(url(ids)).json() == []


def test_an_unknown_account_is_404(client: TestClient, ids: tuple[int, int]) -> None:
    other = "/api/v1/users/me/accounts/999/holdings"
    assert client.get(other).status_code == 404
    assert client.post(other, json={"ticker": "A"}).status_code == 404


def test_another_users_account_is_404(client: TestClient, ids: tuple[int, int], make_user) -> None:  # type: ignore[no-untyped-def]
    make_user("bob")
    theirs = f"/api/v1/users/me/accounts/{ids[1]}/holdings"
    assert client.get(theirs).status_code == 404
    assert client.post(theirs, json={"ticker": "A"}).status_code == 404


def test_the_same_ticker_may_be_held_in_another_account(
    client: TestClient, ids: tuple[int, int]
) -> None:
    other = client.post(
        "/api/v1/users/me/accounts", json={"name": "GIA", "account_type": "GIA"}
    ).json()
    client.post(url(ids), json={"ticker": "AAPL"})
    response = client.post(
        f"/api/v1/users/me/accounts/{other['id']}/holdings", json={"ticker": "AAPL"}
    )
    assert response.status_code == 201


def test_a_holding_is_deleted(client: TestClient, ids: tuple[int, int]) -> None:
    client.post(url(ids), json=NEW)
    assert client.delete(f"{url(ids)}/AAPL").status_code == 204
    assert client.get(url(ids)).json() == []


def test_deleting_a_missing_holding_is_refused(client: TestClient, ids: tuple[int, int]) -> None:
    assert client.delete(f"{url(ids)}/AAPL").status_code == 404
