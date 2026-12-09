"""What each request logs, and how logging starts."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from equicast_api import _logs as logs
from equicast_api._errors import register_error_handlers
from equicast_api._logs import RequestIdMiddleware, _request_id_var, start_logging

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


def lines(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == "equicast.api" and "->" in r.getMessage()]


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    levels: list[str] = []
    monkeypatch.setattr("equicast.setup_logging", levels.append)
    return levels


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


def test_logging_starts_at_the_stored_level(
    started: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast import EquiCast

    monkeypatch.setattr(EquiCast, "log_level", lambda self: "DEBUG")
    start_logging()
    assert started == ["DEBUG"]


def test_logging_starts_at_warning_when_the_setting_cannot_be_read(
    started: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast import EquiCast

    def broken(self: EquiCast) -> str:
        raise OSError("no database")

    monkeypatch.setattr(EquiCast, "log_level", broken)
    start_logging()
    assert started == ["WARNING"]


def test_starting_is_logged(
    started: list[str], monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    from equicast import EquiCast

    monkeypatch.setattr(EquiCast, "log_level", lambda self: "INFO")
    with caplog.at_level(logging.INFO, logger="equicast.api"):
        start_logging()
    assert "logging started at INFO" in caplog.text


def test_the_logger_is_the_api_logger() -> None:
    assert logs.logger.name == "equicast.api"
