"""Request ids."""

import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from equicast_api._config import REQUEST_ID_HEADER
from equicast_api._errors import register_error_handlers
from equicast_api._logs import RequestIdMiddleware, _request_id_var

seen: list[str] = []


@pytest.fixture
def client() -> TestClient:
    seen.clear()
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/thing")
    def thing() -> dict[str, str]:
        seen.append(_request_id_var.get())
        return {"ok": "yes"}

    @app.get("/missing")
    def missing() -> None:
        from fastapi import HTTPException

        raise HTTPException(404, "no")

    @app.get("/boom")
    def boom() -> None:
        from fastapi import HTTPException

        raise HTTPException(503, "down")

    app.add_middleware(RequestIdMiddleware)
    return TestClient(app, raise_server_exceptions=False)


def test_the_header_name() -> None:
    assert REQUEST_ID_HEADER == "X-Request-ID"


def test_the_callers_id_is_reused(client: TestClient) -> None:
    response = client.get("/thing", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"


def test_an_id_is_created_when_there_is_none(client: TestClient) -> None:
    value = client.get("/thing").headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", value)


def test_every_request_gets_its_own_new_id(client: TestClient) -> None:
    ids = {client.get("/thing").headers["X-Request-ID"] for _ in range(5)}
    assert len(ids) == 5


def test_an_empty_header_counts_as_missing(client: TestClient) -> None:
    value = client.get("/thing", headers={"X-Request-ID": ""}).headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", value)


def test_the_id_is_visible_inside_the_request(client: TestClient) -> None:
    client.get("/thing", headers={"X-Request-ID": "inside"})
    assert seen == ["inside"]


def test_the_id_is_reset_after_the_request(client: TestClient) -> None:
    client.get("/thing", headers={"X-Request-ID": "after"})
    assert _request_id_var.get() == "-"


def test_the_default_id_is_a_dash() -> None:
    assert _request_id_var.get() == "-"


def test_error_responses_carry_the_id_too(client: TestClient) -> None:
    for path in ("/missing", "/boom", "/nowhere"):
        assert client.get(path, headers={"X-Request-ID": "e1"}).headers["X-Request-ID"] == "e1"
