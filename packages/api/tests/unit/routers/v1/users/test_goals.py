from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi.testclient import TestClient

URL = "/api/v1/users/me/goals"
ACCOUNTS = "/api/v1/users/me/accounts"


@pytest.fixture
def account(client: TestClient, make_user: Callable[..., object]) -> int:
    """An account holding 1,000 at cost; the fake market has no price for it."""
    make_user()
    made = client.post(ACCOUNTS, json={"name": "ISA", "account_type": "ISA"}).json()
    holding = {"ticker": "AAA", "quantity": 100, "average_price": 10}
    client.post(f"{ACCOUNTS}/{made['id']}/holdings", json=holding)
    return int(made["id"])


def _add(client: TestClient, account: int, name: str = "House", **changes: Any) -> Any:
    body = {
        "name": name,
        "purpose": "buy_home",
        "target_amount": 4000,
        "sources": [{"account_id": account, "share_type": "percent", "share_value": 50}],
        **changes,
    }
    return client.post(URL, json=body)


def test_a_new_goal_reports_its_progress(client: TestClient, account: int) -> None:
    response = _add(client, account, target_date="2030-01-31")
    goal = response.json()
    assert response.status_code == 201
    assert (goal["current_value"], goal["percent"], goal["remaining"]) == (500, 12.5, 3500)
    assert (goal["status"], goal["unpriced_count"], goal["target_date"]) == (
        "active",
        1,
        "2030-01-31",
    )
    assert goal["sources"][0]["name"] == "ISA"
    assert client.get(f"{URL}/{goal['id']}").json() == goal


def test_changes_keep_what_is_left_out_and_can_clear_the_date(
    client: TestClient, account: int
) -> None:
    goal = _add(client, account, target_date="2030-01-31").json()
    changed = client.patch(f"{URL}/{goal['id']}", json={"name": "Home", "target_date": None})
    body = changed.json()
    assert (body["name"], body["target_date"], body["target_amount"]) == ("Home", None, 4000)


def test_a_reached_goal_is_achieved_and_can_be_reopened(client: TestClient, account: int) -> None:
    goal = _add(client, account, target_amount=400).json()
    assert goal["status"] == "achieved"
    reopened = client.post(f"{URL}/{goal['id']}/reopen")
    assert reopened.json()["status"] == "active"


def test_the_list_filters_and_sorts(client: TestClient, account: int) -> None:
    _add(client, account, "Beta")
    _add(client, account, "Alpha", purpose="holiday", sources=[])
    names = [g["name"] for g in client.get(URL, params={"sort": "name"}).json()]
    assert names == ["Alpha", "Beta"]
    funded = client.get(URL, params={"account_id": account}).json()
    assert [g["name"] for g in funded] == ["Beta"]
    assert [g["name"] for g in client.get(URL, params={"purpose": "holiday"}).json()] == ["Alpha"]


def test_goals_are_ordered_archived_and_deleted(client: TestClient, account: int) -> None:
    first, second = (_add(client, account, name).json()["id"] for name in ("One", "Two"))
    ordered = client.put(f"{URL}/order", json={"ids": [second, first]}).json()
    assert [g["id"] for g in ordered] == [second, first]
    assert client.put(f"{URL}/{first}/archive").json()["status"] == "archived"
    assert client.delete(f"{URL}/{first}/archive").json()["status"] == "active"
    assert client.delete(f"{URL}/{first}").status_code == 204
    assert client.get(f"{URL}/{first}").status_code == 404


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"target_amount": 0}, 422),
        ({"purpose": "other"}, 422),
        ({"sources": [{"account_id": 999, "share_type": "percent", "share_value": 1}]}, 404),
        ({"sources": [{"share_type": "percent", "share_value": 1}]}, 422),
    ],
)
def test_invalid_goals_are_refused(
    client: TestClient, account: int, changes: dict[str, Any], status: int
) -> None:
    assert _add(client, account, **changes).status_code == status


def test_the_icon_is_kept_until_cleared(client: TestClient, account: int) -> None:
    goal = _add(client, account, icon="bs:BsHouse").json()
    kept = client.patch(f"{URL}/{goal['id']}", json={"name": "Home"}).json()
    cleared = client.patch(f"{URL}/{goal['id']}", json={"icon": None}).json()
    assert (goal["icon"], kept["icon"], cleared["icon"]) == ("bs:BsHouse", "bs:BsHouse", None)
