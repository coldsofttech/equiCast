import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import JSONResponse

from equicast_api import _security as security
from equicast_api._config import API_CSP, DOCS_PREFIXES, HSTS
from equicast_api._errors import _PROBLEM_JSON, register_error_handlers
from equicast_api._security import BodyLimitMiddleware, SecurityHeadersMiddleware


def build(*, headers_for: str = "/") -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/thing")
    def thing() -> dict[str, str]:
        return {"x": "y"}

    @app.get("/docs")
    def docs() -> dict[str, str]:
        return {"docs": "yes"}

    @app.get("/redoc/page")
    def redoc() -> dict[str, str]:
        return {"redoc": "yes"}

    @app.get("/preset")
    def preset() -> JSONResponse:
        return JSONResponse(
            {},
            headers={"X-Frame-Options": "SAMEORIGIN", "Cache-Control": "max-age=60"},
        )

    @app.post("/upload")
    def upload(payload: dict[str, str]) -> dict[str, int]:
        return {"size": len(payload)}

    return app


@pytest.fixture
def headers_client() -> TestClient:
    app = build()
    app.add_middleware(SecurityHeadersMiddleware)
    return TestClient(app)


def limited(max_bytes: int) -> TestClient:
    app = build()
    app.add_middleware(BodyLimitMiddleware, max_bytes=max_bytes)
    return TestClient(app)


# --- constants ----------------------------------------------------------------------------------


def test_the_constants() -> None:
    assert DOCS_PREFIXES == ("/docs", "/redoc")
    assert API_CSP == "default-src 'none'; frame-ancestors 'none'"
    assert HSTS == "max-age=31536000; includeSubDomains"


# --- security headers ---------------------------------------------------------------------------


def test_every_response_gets_the_basic_headers(headers_client: TestClient) -> None:
    headers = headers_client.get("/health").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["Content-Security-Policy"] == API_CSP


def test_only_api_paths_are_marked_uncacheable(headers_client: TestClient) -> None:
    assert headers_client.get("/api/v1/thing").headers["Cache-Control"] == "no-store"
    assert "Cache-Control" not in headers_client.get("/health").headers


@pytest.mark.parametrize("path", ["/docs", "/redoc/page"])
def test_the_docs_get_no_content_security_policy(headers_client: TestClient, path: str) -> None:
    headers = headers_client.get(path).headers
    assert "Content-Security-Policy" not in headers
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_headers_already_set_are_kept(headers_client: TestClient) -> None:
    headers = headers_client.get("/preset").headers
    assert headers["X-Frame-Options"] == "SAMEORIGIN"
    assert headers["Cache-Control"] == "max-age=60"
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_hsts_is_only_sent_over_https() -> None:
    app = build()
    app.add_middleware(SecurityHeadersMiddleware)
    assert "Strict-Transport-Security" not in TestClient(app).get("/health").headers
    secure = TestClient(app, base_url="https://testserver").get("/health")
    assert secure.headers["Strict-Transport-Security"] == HSTS


def test_error_responses_get_the_headers_too(headers_client: TestClient) -> None:
    response = headers_client.get("/nowhere")
    assert response.status_code == 404
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["content-type"].startswith(_PROBLEM_JSON)


def test_the_body_of_a_response_is_not_touched(headers_client: TestClient) -> None:
    assert headers_client.get("/health").json() == {"status": "ok"}


# --- the body limit -----------------------------------------------------------------------------


def test_a_body_within_the_limit_passes() -> None:
    assert limited(1000).post("/upload", json={"a": "b"}).json() == {"size": 1}


def test_a_body_above_the_limit_is_413() -> None:
    response = limited(10).post("/upload", json={"a": "b" * 50})
    assert response.status_code == 413
    assert response.json()["detail"] == "Request body is larger than 10 bytes."
    assert response.headers["content-type"].startswith(_PROBLEM_JSON)


def test_a_body_of_exactly_the_limit_passes() -> None:
    body = b'{"a": "b"}'
    client = limited(len(body))
    ok = client.post("/upload", content=body, headers={"Content-Type": "application/json"})
    assert ok.status_code == 200
    over = limited(len(body) - 1).post(
        "/upload", content=body, headers={"Content-Type": "application/json"}
    )
    assert over.status_code == 413


def test_requests_without_a_body_pass() -> None:
    assert limited(1).get("/health").status_code == 200


@pytest.mark.parametrize("declared", ["abc", "-5", "1.5", ""])
def test_an_unreadable_length_is_not_refused_by_this_middleware(declared: str) -> None:
    response = limited(10).get("/health", headers={"Content-Length": declared})
    assert response.status_code != 413


def test_the_limit_is_kept_on_the_middleware() -> None:
    assert BodyLimitMiddleware(app=lambda *a: None, max_bytes=42)._max_bytes == 42  # type: ignore[arg-type]


def test_a_refused_request_never_reaches_the_route() -> None:
    reached: list[int] = []
    app = FastAPI()
    register_error_handlers(app)

    @app.post("/x")
    def route() -> None:
        reached.append(1)

    app.add_middleware(BodyLimitMiddleware, max_bytes=2)
    TestClient(app).post("/x", content=b"too long for the limit")
    assert reached == []


def test_the_module_exposes_both_middlewares() -> None:
    assert security.SecurityHeadersMiddleware is SecurityHeadersMiddleware
    assert security.BodyLimitMiddleware is BodyLimitMiddleware
