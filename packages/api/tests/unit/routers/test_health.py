from equicast import __version__
from fastapi.testclient import TestClient

from equicast_api._routers import _health as health
from equicast_api._schemas import HealthResponse, ReadyResponse


def test_health_is_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_the_library_version(client: TestClient) -> None:
    assert client.get("/ready").json() == {"status": "ready", "version": __version__}


def test_the_probes_need_no_authentication(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from equicast_api._config import get_settings
    from equicast_api._main import create_app

    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "api_key")
    monkeypatch.setenv("EQUICAST_API_API_KEYS", '["s3cret"]')
    get_settings.cache_clear()
    open_client = TestClient(create_app())
    assert open_client.get("/health").status_code == 200
    assert open_client.get("/ready").status_code == 200


def test_only_get_is_allowed(client: TestClient) -> None:
    assert client.post("/health").status_code == 405
    assert client.delete("/ready").status_code == 405


def test_the_routes_are_tagged_health() -> None:
    assert health.router.tags == ["health"]
    assert {route.path for route in health.router.routes} == {"/health", "/ready"}  # type: ignore[attr-defined]


def test_the_handlers_return_the_schemas() -> None:
    import asyncio

    assert asyncio.run(health.health()) == HealthResponse()
    assert asyncio.run(health.ready()) == ReadyResponse(version=__version__)
