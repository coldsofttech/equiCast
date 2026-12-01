"""Tests for the log endpoints."""

import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from equicast import setup_logging
from equicast.db import default_log_dir
from equicast_api.main import create_app
from equicast_api.routers.v1 import logs as logs_router

URL = "/api/v1/logs"


@pytest.fixture
def client() -> Iterator[TestClient]:
    logs_router._recent.clear()
    setup_logging("WARNING")
    yield TestClient(create_app())
    for name in logging.Logger.manager.loggerDict:
        if name.startswith(("equicast", "uvicorn", "fastapi")):
            logging.getLogger(name).handlers.clear()


def _api_log() -> str:
    for handler in logging.getLogger("equicast.desktop").handlers:
        handler.flush()
    return (default_log_dir() / "api.log").read_text("utf-8")


def test_ui_entry_is_written_to_api_log_and_redacted(client: TestClient) -> None:
    reply = client.post(
        URL, json={"level": "ERROR", "message": "failed token=abc123", "source": "Screener"}
    )
    assert reply.status_code == 204
    text = _api_log()
    assert "ERROR | equicast.desktop | [Screener] failed token=***" in text
    assert "abc123" not in text


def test_entries_below_warning_are_refused(client: TestClient) -> None:
    assert client.post(URL, json={"level": "INFO", "message": "hi"}).status_code == 422


def test_long_message_is_refused(client: TestClient) -> None:
    body = {"level": "ERROR", "message": "x" * 5_000}
    assert client.post(URL, json=body).status_code == 422


def test_entries_are_rate_limited(client: TestClient) -> None:
    body = {"level": "WARNING", "message": "again"}
    codes = [client.post(URL, json=body).status_code for _ in range(logs_router.RATE_LIMIT + 1)]
    assert codes[-1] == 429
    assert set(codes[:-1]) == {204}


def test_level_can_be_read_and_changed_live(client: TestClient) -> None:
    assert client.get(f"{URL}/level").json()["level"] == "WARNING"
    assert client.put(f"{URL}/level", json={"level": "DEBUG"}).status_code == 204
    assert client.get(f"{URL}/level").json()["level"] == "DEBUG"
    assert logging.getLogger("equicast.api").level == logging.DEBUG
    assert client.put(f"{URL}/level", json={"level": "TRACE"}).status_code == 422


def test_delete_logs_empties_the_files(client: TestClient) -> None:
    client.post(URL, json={"level": "ERROR", "message": "old"})
    assert "old" in _api_log()
    assert client.delete(URL).status_code == 204
    assert _api_log() == ""
