from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/accounts"


def test_the_list_leaves_today_out_by_default(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    client.post(BASE, json={"name": "ISA", "account_type": "ISA"})
    [account] = client.get(BASE).json()
    assert account["today_change"] is None
    assert account["today_pct"] is None


def test_include_today_adds_empty_figures_without_holdings(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    client.post(BASE, json={"name": "ISA", "account_type": "ISA"})
    response = client.get(BASE, params={"include": "today"})
    assert response.status_code == 200
    [account] = response.json()
    assert account["today_change"] is None
    assert account["today_pct"] is None


def test_an_unknown_include_is_422(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert client.get(BASE, params={"include": "tomorrow"}).status_code == 422
