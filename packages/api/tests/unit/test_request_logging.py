import logging
import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from equicast_api import logs
from equicast_api.config import REQUEST_ID_HEADER
from equicast_api.errors import register_error_handlers
from equicast_api.logs import RequestIdMiddleware, request_id_var, start_logging

seen: list[str] = []


@pytest.fixture
def client() -> TestClient:
    seen.clear()
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/thing")
    def thing() -> dict[str, str]:
        seen.append(request_id_var.get())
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


# --- the request id -----------------------------------------------------------------------------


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
    assert request_id_var.get() == "-"


def test_the_default_id_is_a_dash() -> None:
    assert request_id_var.get() == "-"


def test_error_responses_carry_the_id_too(client: TestClient) -> None:
    for path in ("/missing", "/boom", "/nowhere"):
        assert client.get(path, headers={"X-Request-ID": "e1"}).headers["X-Request-ID"] == "e1"


# --- the log line -------------------------------------------------------------------------------


def lines(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == "equicast.api" and "->" in r.getMessage()]


def test_each_request_is_logged_at_info(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="equicast.api"):
        client.get("/thing", headers={"X-Request-ID": "r1"})
    [record] = lines(caplog)
    assert record.levelno == logging.INFO
    assert record.getMessage() == "GET /thing -> 200 (request r1)"


def test_client_errors_are_logged_at_info(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="equicast.api"):
        client.get("/missing", headers={"X-Request-ID": "r2"})
    [record] = lines(caplog)
    assert (record.levelno, record.getMessage()) == (
        logging.INFO,
        "GET /missing -> 404 (request r2)",
    )


def test_server_errors_are_logged_at_warning(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="equicast.api"):
        client.get("/boom", headers={"X-Request-ID": "r3"})
    [record] = lines(caplog)
    assert (record.levelno, record.getMessage()) == (
        logging.WARNING,
        "GET /boom -> 503 (request r3)",
    )


def test_the_query_string_and_body_are_never_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="equicast.api"):
        client.get("/thing?token=abc123&q=secret")
        client.post("/thing", content=b"password=hunter2")
    text = " ".join(r.getMessage() for r in lines(caplog))
    assert "abc123" not in text
    assert "secret" not in text
    assert "hunter2" not in text
    assert "GET /thing ->" in text
    assert "POST /thing -> 405" in text


def test_the_method_and_path_are_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="equicast.api"):
        client.delete("/thing")
    assert "DELETE /thing -> 405" in lines(caplog)[0].getMessage()


# --- start_logging ------------------------------------------------------------------------------


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    levels: list[str] = []
    monkeypatch.setattr("equicast.setup_logging", levels.append)
    return levels


def test_logging_starts_at_the_stored_level(
    started: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    class Store:
        log_level = "DEBUG"

    monkeypatch.setattr("equicast.AppSettingsStore", Store)
    start_logging()
    assert started == ["DEBUG"]


def test_logging_starts_at_warning_when_the_setting_cannot_be_read(
    started: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    class Broken:
        def __init__(self) -> None:
            raise OSError("no database")

    monkeypatch.setattr("equicast.AppSettingsStore", Broken)
    start_logging()
    assert started == ["WARNING"]


def test_a_failure_reading_the_level_property_also_falls_back(
    started: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    class Odd:
        @property
        def log_level(self) -> str:
            raise RuntimeError("bad row")

    monkeypatch.setattr("equicast.AppSettingsStore", Odd)
    start_logging()
    assert started == ["WARNING"]


def test_starting_is_logged(
    started: list[str], monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    class Store:
        log_level = "INFO"

    monkeypatch.setattr("equicast.AppSettingsStore", Store)
    with caplog.at_level(logging.INFO, logger="equicast.api"):
        start_logging()
    assert "logging started at INFO" in caplog.text


def test_the_logger_is_the_api_logger() -> None:
    assert logs.logger.name == "equicast.api"
