import httpx2 as httpx

PROBLEM_JSON = "application/problem+json"


def test_screener_status_shape(base_url: str, user_id: int) -> None:
    body = httpx.get(f"{base_url}/api/v1/users/{user_id}/market/screener/status").json()

    assert {"state", "done", "total", "ready", "max_threads"} <= body.keys()


def test_screener_groups_are_lists_of_counted_names(base_url: str, user_id: int) -> None:
    for path in ("sectors", "industries"):
        response = httpx.get(f"{base_url}/api/v1/users/{user_id}/market/screener/{path}")

        assert response.status_code == 200
        assert all({"name", "count"} <= item.keys() for item in response.json())


def test_screener_exchanges_are_lists_of_counted_codes(base_url: str, user_id: int) -> None:
    response = httpx.get(f"{base_url}/api/v1/users/{user_id}/market/screener/exchanges")

    assert response.status_code == 200
    assert all({"code", "count"} <= item.keys() for item in response.json())


def test_invalid_query_is_a_problem_document(base_url: str, user_id: int) -> None:
    response = httpx.get(
        f"{base_url}/api/v1/users/{user_id}/market/screener/exchanges", params={"type": "bogus"}
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
    assert response.json()["status"] == 422


def test_unknown_route_is_a_problem_document(base_url: str) -> None:
    response = httpx.get(f"{base_url}/api/v1/does-not-exist")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
