import pytest
from equicast import __version__
from fastapi.testclient import TestClient
from starlette.middleware.cors import CORSMiddleware

from equicast_api._auth import authenticate, embedded_principal
from equicast_api._config import get_settings
from equicast_api._logs import RequestIdMiddleware
from equicast_api._main import create_app
from equicast_api._security import BodyLimitMiddleware, SecurityHeadersMiddleware


def middleware(app: object) -> list[type]:
    return [m.cls for m in app.user_middleware]  # type: ignore[attr-defined]


@pytest.fixture(autouse=True)
def _settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "none")
    get_settings.cache_clear()


# --- the application ----------------------------------------------------------------------------


def test_the_app_describes_itself() -> None:
    app = create_app()
    assert app.title == "example-api"
    assert app.version == __version__
    assert "equicast" in app.description


def test_every_call_builds_a_new_app() -> None:
    assert create_app() is not create_app()


def test_the_routes_are_mounted() -> None:
    client = TestClient(create_app())
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    assert client.get("/api/v1/whoami").status_code == 200


def test_the_v1_routes_live_under_the_api_prefix() -> None:
    client = TestClient(create_app())
    assert client.get("/whoami").status_code == 404
    assert client.get("/api/whoami").status_code == 404


# --- the docs -----------------------------------------------------------------------------------


def test_the_docs_are_off_by_default() -> None:
    app = create_app()
    assert (app.docs_url, app.redoc_url, app.openapi_url) == (None, None, None)


def test_the_docs_can_be_switched_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_DOCS_ENABLED", "true")
    get_settings.cache_clear()
    app = create_app()
    assert (app.docs_url, app.redoc_url, app.openapi_url) == ("/docs", "/redoc", "/openapi.json")


# --- the middleware -----------------------------------------------------------------------------


def test_the_standalone_stack_from_the_outside_in() -> None:
    # Middleware added last runs first, so the list reads outermost first.
    assert middleware(create_app()) == [
        RequestIdMiddleware,
        SecurityHeadersMiddleware,
        BodyLimitMiddleware,
    ]


def test_the_embedded_stack_leaves_out_the_security_headers() -> None:
    assert middleware(create_app(embedded=True)) == [RequestIdMiddleware, BodyLimitMiddleware]


def test_cors_is_added_only_when_origins_are_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    assert CORSMiddleware not in middleware(create_app())
    monkeypatch.setenv("EQUICAST_API_CORS_ORIGINS", '["https://app.example"]')
    get_settings.cache_clear()
    stack = middleware(create_app())
    assert stack[0] is CORSMiddleware


def test_cors_allows_only_the_listed_methods_and_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_CORS_ORIGINS", '["https://app.example"]')
    get_settings.cache_clear()
    client = TestClient(create_app())
    response = client.options(
        "/health",
        headers={
            "Origin": "https://app.example",
            "Access-Control-Request-Method": "DELETE",
            "Access-Control-Request-Headers": "X-API-Key, Content-Type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://app.example"
    allowed = response.headers["access-control-allow-methods"]
    assert "DELETE" in allowed
    assert "OPTIONS" not in allowed
    refused = client.options(
        "/health",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in refused.headers


def test_the_body_limit_comes_from_the_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_MAX_BODY_BYTES", "7")
    get_settings.cache_clear()
    client = TestClient(create_app())
    assert client.post("/api/v1/auth/login", content=b"x" * 50).status_code == 413


# --- authentication -----------------------------------------------------------------------------


def test_the_standalone_app_checks_its_authentication_at_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "api_key")
    monkeypatch.delenv("EQUICAST_API_API_KEYS", raising=False)
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="EQUICAST_API_API_KEYS"):
        create_app()


def test_the_embedded_app_skips_that_check(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "api_key")
    monkeypatch.delenv("EQUICAST_API_API_KEYS", raising=False)
    get_settings.cache_clear()
    assert create_app(embedded=True) is not None


def test_only_the_embedded_app_replaces_the_authentication() -> None:
    assert authenticate not in create_app().dependency_overrides
    assert create_app(embedded=True).dependency_overrides[authenticate] is embedded_principal


def test_embedded_must_be_given_by_keyword() -> None:
    with pytest.raises(TypeError):
        create_app(True)  # type: ignore[call-arg]


def test_a_key_is_needed_when_authentication_is_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "api_key")
    monkeypatch.setenv("EQUICAST_API_API_KEYS", '["s3cret"]')
    get_settings.cache_clear()
    client = TestClient(create_app())
    assert client.get("/api/v1/whoami").status_code == 401
    assert client.get("/api/v1/whoami", headers={"X-API-Key": "s3cret"}).status_code == 200
    assert client.get("/health").status_code == 200  # the health routes are open


# --- the whole stack together -------------------------------------------------------------------


def test_a_response_from_the_standalone_app_has_every_layer() -> None:
    response = TestClient(create_app()).get("/api/v1/whoami", headers={"X-Request-ID": "main-1"})
    assert response.headers["X-Request-ID"] == "main-1"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"


def test_a_response_from_the_embedded_app_has_no_duplicate_security_headers() -> None:
    response = TestClient(create_app(embedded=True)).get("/api/v1/whoami")
    assert "X-Content-Type-Options" not in response.headers
    assert response.headers["X-Request-ID"]


def test_errors_are_problem_documents() -> None:
    response = TestClient(create_app()).get("/api/v1/nowhere")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
