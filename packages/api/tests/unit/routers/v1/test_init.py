from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from equicast_api._routers import _v1 as v1


def test_the_router_is_exported() -> None:
    assert v1.__all__ == ["router"]


def test_every_area_of_the_api_is_mounted(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user()
    probes = [
        ("GET", "/api/v1/auth/status", 200),
        ("GET", "/api/v1/settings/options", 200),
        ("GET", "/api/v1/logs/level", 200),
        ("GET", "/api/v1/users/me/accounts", 200),
        ("GET", "/api/v1/users/me/market/screener", 200),
        ("GET", "/api/v1/whoami", 200),
    ]
    for method, path, status in probes:
        assert client.request(method, path).status_code == status, path


def test_nothing_is_served_outside_the_version_prefix(client: TestClient) -> None:
    for path in ("/auth/status", "/settings/options", "/market/search", "/whoami"):
        assert client.get(path).status_code == 404


def test_the_routes_are_tagged_by_area(client: TestClient) -> None:
    client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
    from equicast_api._config import get_settings
    from equicast_api._main import create_app

    get_settings.cache_clear()
    app = create_app()
    app.openapi_url = "/openapi.json"
    app.openapi_schema = None
    schema = app.openapi()
    tags = {tag for path in schema["paths"].values() for op in path.values() for tag in op["tags"]}
    assert {
        "auth",
        "users",
        "settings",
        "logs",
        "accounts",
        "holdings",
        "isin",
        "pies",
        "market",
        "v1",
    } <= tags


def test_every_documented_path_is_under_the_expected_prefixes() -> None:
    from equicast_api._config import get_settings
    from equicast_api._main import create_app

    get_settings.cache_clear()
    schema = create_app().openapi()
    assert all(path.startswith(("/api/v1/", "/health", "/ready")) for path in schema["paths"])
    instruments = "/api/v1/users/me/market/instruments/"
    assert any(path.startswith(instruments) for path in schema["paths"])
