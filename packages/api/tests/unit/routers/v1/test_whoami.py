from fastapi.testclient import TestClient

from equicast_api._auth import Principal, authenticate
from equicast_api._routers._v1 import _whoami as whoami
from equicast_api._schemas._v1 import WhoAmIResponse


def test_the_caller_is_anonymous_without_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/whoami").json() == {"subject": "anonymous", "method": "none"}


def test_the_caller_comes_from_the_authentication_dependency(client: TestClient) -> None:
    client.app.dependency_overrides[authenticate] = lambda: Principal("ada", "magic")  # type: ignore[attr-defined]
    assert client.get("/api/v1/whoami").json() == {"subject": "ada", "method": "magic"}


def test_only_get_is_allowed(client: TestClient) -> None:
    assert client.post("/api/v1/whoami").status_code == 405


def test_the_handler_returns_the_schema() -> None:
    assert whoami.whoami(Principal("ada", "key")) == WhoAmIResponse(subject="ada", method="key")


def test_a_failed_authentication_is_documented_as_401() -> None:
    route = next(r for r in whoami.router.routes if r.path == "/whoami")  # type: ignore[attr-defined]
    assert 401 in route.responses  # type: ignore[attr-defined]
