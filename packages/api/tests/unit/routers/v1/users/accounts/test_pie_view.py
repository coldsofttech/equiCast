import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/accounts"


@pytest.fixture
def pie_url(client: TestClient, make_user) -> str:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(BASE, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{BASE}/{account['id']}/pies", json={"name": "Tech"}).json()
    return f"{BASE}/{account['id']}/pies/{pie['id']}"


def test_info_names_the_pie_and_its_account(client: TestClient, pie_url: str) -> None:
    body = client.get(f"{pie_url}/info").json()
    assert body["name"] == "Tech"
    assert body["account_name"] == "ISA"
    assert body["has_transactions"] is False


def test_an_empty_pie_has_zero_metrics(client: TestClient, pie_url: str) -> None:
    body = client.get(f"{pie_url}/metrics").json()
    assert body["value"] == 0
    assert body["holdings_count"] == 0
    details = client.get(f"{pie_url}/metrics/details").json()
    assert details["best"] is None
    assert details["realised"] == 0


def test_an_empty_pie_has_no_quantities_or_icons(client: TestClient, pie_url: str) -> None:
    assert client.get(f"{pie_url}/holdings/quantities").json() == []
    assert client.get(f"{pie_url}/holding-icons").json() == {"icons": {}}


@pytest.mark.parametrize(
    "suffix", ["info", "metrics", "metrics/details", "holdings/quantities", "holding-icons"]
)
def test_a_missing_pie_is_404(client: TestClient, pie_url: str, suffix: str) -> None:
    account_url = pie_url.rsplit("/pies/", 1)[0]
    assert client.get(f"{account_url}/pies/9999/{suffix}").status_code == 404
