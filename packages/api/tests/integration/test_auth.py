import httpx2 as httpx

PROBLEM_JSON = "application/problem+json"


def test_missing_key_is_rejected(secured_url: str) -> None:
    response = httpx.get(f"{secured_url}/api/v1/whoami")

    assert response.status_code == 401
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
    assert response.headers["www-authenticate"] == "ApiKey"


def test_wrong_key_is_rejected(secured_url: str) -> None:
    response = httpx.get(f"{secured_url}/api/v1/whoami", headers={"X-API-Key": "nope"})

    assert response.status_code == 401


def test_valid_key_is_accepted(secured_url: str, api_key: str) -> None:
    response = httpx.get(f"{secured_url}/api/v1/whoami", headers={"X-API-Key": api_key})

    assert response.status_code == 200
    assert response.json() == {"subject": "api-key", "method": "api_key"}


def test_health_needs_no_key(secured_url: str) -> None:
    assert httpx.get(f"{secured_url}/health").status_code == 200


def test_auth_off_gives_anonymous_caller(base_url: str) -> None:
    response = httpx.get(f"{base_url}/api/v1/whoami")

    assert response.status_code == 200
    assert response.json() == {"subject": "anonymous", "method": "none"}
