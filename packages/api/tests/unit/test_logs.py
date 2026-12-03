"""Tests for the log endpoints."""

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from equicast import AppSettingsStore, setup_logging
from equicast.db import default_log_dir
from fastapi.testclient import TestClient

from equicast_api.config import RATE_LIMIT, RATE_WINDOW_SECONDS
from equicast_api.main import create_app
from equicast_api.routers.v1 import logs as logs_router
from equicast_api.routers.v1.logs import get_app_settings

URL = "/api/v1/logs"


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    logs_router._recent.clear()
    setup_logging("WARNING")
    app = create_app()
    app.dependency_overrides[get_app_settings] = lambda: AppSettingsStore(tmp_path / "api.db")
    yield TestClient(app)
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
    codes = [client.post(URL, json=body).status_code for _ in range(RATE_LIMIT + 1)]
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


# --- more of the log router -----------------------------------------------------------------------


def test_the_limits() -> None:
    assert RATE_WINDOW_SECONDS == 60
    assert RATE_LIMIT == 60


def test_one_line_keeps_a_message_on_one_line() -> None:
    assert logs_router._one_line("a\r\nb\nc\rd") == "a  b c d"
    assert logs_router._one_line("plain") == "plain"


def test_the_window_lets_old_entries_expire(monkeypatch: pytest.MonkeyPatch) -> None:
    logs_router._recent.clear()
    now = [1000.0]
    monkeypatch.setattr("equicast_api.routers.v1.logs.time.monotonic", lambda: now[0])
    assert all(logs_router._allow() for _ in range(RATE_LIMIT))
    assert logs_router._allow() is False
    now[0] += RATE_WINDOW_SECONDS + 1
    assert logs_router._allow() is True
    logs_router._recent.clear()


def test_a_refused_entry_does_not_use_up_the_window(monkeypatch: pytest.MonkeyPatch) -> None:
    logs_router._recent.clear()
    for _ in range(RATE_LIMIT):
        logs_router._allow()
    before = len(logs_router._recent)
    logs_router._allow()
    assert len(logs_router._recent) == before
    logs_router._recent.clear()


def test_an_entry_without_a_source_has_no_brackets(client: TestClient) -> None:
    client.post(URL, json={"level": "WARNING", "message": "plain message"})
    text = _api_log()
    assert "WARNING | equicast.desktop | plain message" in text


def test_newlines_in_the_message_and_source_cannot_forge_a_log_line(client: TestClient) -> None:
    client.post(
        URL,
        json={"level": "ERROR", "message": "first\nERROR | fake | forged", "source": "a\nb"},
    )
    lines = [line for line in _api_log().splitlines() if "forged" in line]
    assert len(lines) == 1
    assert lines[0].split(" | ")[1:3] == ["ERROR", "equicast.desktop"]
    assert "[a b] first ERROR | fake | forged" in lines[0]


def test_a_stack_follows_the_message_on_its_own_lines(client: TestClient) -> None:
    client.post(URL, json={"level": "ERROR", "message": "failed", "stack": "Error: x\n    at foo"})
    text = _api_log()
    assert "failed\nError: x\n    at foo" in text


@pytest.mark.parametrize("level", ["WARNING", "ERROR", "CRITICAL"])
def test_every_accepted_level_is_written_at_that_level(client: TestClient, level: str) -> None:
    client.post(URL, json={"level": level, "message": f"at {level}"})
    assert f"{level} | equicast.desktop | at {level}" in _api_log()


@pytest.mark.parametrize(
    "body",
    [
        {"level": "ERROR", "message": ""},
        {"level": "ERROR"},
        {"message": "no level"},
        {"level": "ERROR", "message": "m", "source": "s" * 201},
        {"level": "ERROR", "message": "m", "stack": "s" * 8_001},
        {"level": "error", "message": "lower case"},
    ],
)
def test_invalid_entries_are_422(client: TestClient, body: dict[str, str]) -> None:
    assert client.post(URL, json=body).status_code == 422


def test_the_level_response_lists_the_choices(client: TestClient) -> None:
    assert client.get(f"{URL}/level").json() == {
        "level": "WARNING",
        "levels": ["WARNING", "INFO", "DEBUG"],
    }


def test_the_level_choice_is_kept_for_the_next_read(client: TestClient) -> None:
    client.put(f"{URL}/level", json={"level": "INFO"})
    assert client.get(f"{URL}/level").json()["level"] == "INFO"


@pytest.mark.parametrize("level", ["", "info", "TRACE", "ERROR"])
def test_an_unsupported_level_is_422_and_the_old_one_stays(client: TestClient, level: str) -> None:
    assert client.put(f"{URL}/level", json={"level": level}).status_code == 422
    assert client.get(f"{URL}/level").json()["level"] == "WARNING"


def test_the_dependency_builds_one_settings_store_per_process() -> None:
    logs_router.get_app_settings.cache_clear()
    assert logs_router.get_app_settings() is logs_router.get_app_settings()
