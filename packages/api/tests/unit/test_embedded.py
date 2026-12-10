import equicast
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from starlette.exceptions import HTTPException
from starlette.responses import PlainTextResponse

from equicast_api import _embedded, _lifecycle, _logs, _sessions, embedded_api
from equicast_api._routers._v1._users import _isin


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "api_key")
    monkeypatch.setenv("EQUICAST_API_API_KEYS", '["s3cret"]')
    monkeypatch.setattr(_logs, "start_logging", lambda: calls.append("logging"))
    monkeypatch.setattr(_embedded, "_refresh_in_background", lambda: None)
    monkeypatch.setattr(_lifecycle, "_shutdown_screener", lambda: calls.append("shutdown"))
    return calls


def test_routes_are_served_without_an_api_key(calls: list[str]) -> None:
    app = FastAPI()
    with embedded_api() as api:
        app.include_router(api.router, prefix="/api")
        response = TestClient(app).get("/api/v1/whoami")

    assert response.status_code == 200
    assert response.json()["method"] == "none"
    assert calls == ["logging", "shutdown"]


def test_only_api_paths_get_the_api_error_format_and_request_id(calls: list[str]) -> None:
    app = FastAPI()
    with embedded_api() as api:
        app.include_router(api.router, prefix="/api")
        api.install(app)
        client = TestClient(app)
        inside = client.get("/api/v1/nothing")
        outside = client.get("/nothing")
        too_big = client.post("/api/v1/auth/login", content=b"x" * 20_000_000)

    assert inside.headers["content-type"] == "application/problem+json"
    assert "x-request-id" in inside.headers
    assert outside.json() == {"detail": "Not Found"}
    assert "x-request-id" not in outside.headers
    assert too_big.status_code == 413


def test_the_hosts_sync_error_handler_still_answers_its_own_paths(calls: list[str]) -> None:
    app = FastAPI()

    def host_error(request: Request, exc: Exception) -> PlainTextResponse:
        return PlainTextResponse("host", status_code=404)

    app.add_exception_handler(HTTPException, host_error)
    with embedded_api() as api:
        app.include_router(api.router, prefix="/api")
        api.install(app)
        client = TestClient(app)
        inside = client.get("/api/v1/nothing")
        outside = client.get("/nothing")

    assert inside.headers["content-type"] == "application/problem+json"
    assert (outside.status_code, outside.text) == (404, "host")


def test_the_screener_is_stopped_when_the_host_fails(calls: list[str]) -> None:
    with pytest.raises(RuntimeError), embedded_api():
        raise RuntimeError

    assert calls == ["logging", "shutdown"]


def test_community_lists_are_applied_then_refreshed_then_the_screener_is_started(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def community(name: str) -> type:
        class Community:
            def apply(self) -> None:
                calls.append(f"{name}.apply")

            def refresh_and_apply(self) -> None:
                calls.append(f"{name}.refresh")

        return Community

    class Store:
        def refresh_community(self) -> None:
            calls.append("isins.refresh")

    monkeypatch.setattr(equicast, "CommunityFundFamilies", community("families"))
    monkeypatch.setattr(equicast, "CommunityIndexProviders", community("providers"))
    monkeypatch.setattr(equicast, "CommunityTickers", community("tickers"))
    monkeypatch.setattr(_sessions, "get_equicast", object)
    monkeypatch.setattr(_isin, "_get_isin_store", lambda equicast: Store())
    monkeypatch.setattr(_lifecycle, "_start_due_syncs", lambda: calls.append("screener.start"))

    _embedded._refresh_in_background()

    assert calls == [
        "families.apply",
        "providers.apply",
        "tickers.apply",
        "isins.refresh",
        "families.refresh",
        "providers.refresh",
        "tickers.refresh",
        "screener.start",
    ]
