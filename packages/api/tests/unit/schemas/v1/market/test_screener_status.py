"""The Screener's status, refresh and ticker-request models."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    RefreshModeRequest,
    ScreenerStatusResponse,
    ThreadsRequest,
    TickerRequestResponse,
)


def status(**fields: object) -> ScreenerStatusResponse:
    base = {"state": "idle", "done": 0, "total": 0, "ready": 0, "refresh_mode": "daily"}
    return ScreenerStatusResponse(**{**base, **fields})  # type: ignore[arg-type]


def test_a_status_has_defaults_for_its_optional_parts() -> None:
    body = status()
    assert body.model_dump() == {
        "state": "idle",
        "done": 0,
        "total": 0,
        "ready": 0,
        "last_completed": None,
        "refresh_mode": "daily",
        "error": "",
        "rate_limited": False,
        "resume_in": 0,
        "phase": "prices",
        "threads": 0,
        "max_threads": 1,
        "growth": 0,
        "in_scope": 0,
    }


@pytest.mark.parametrize("state", ["idle", "running", "failed"])
def test_the_states(state: str) -> None:
    assert status(state=state).state == state


@pytest.mark.parametrize("state", ["", "done", "IDLE"])
def test_an_unknown_state_is_refused(state: str) -> None:
    with pytest.raises(ValidationError):
        status(state=state)


@pytest.mark.parametrize("mode", ["daily", "weekly", "manual"])
def test_the_refresh_modes(mode: str) -> None:
    assert status(refresh_mode=mode).refresh_mode == mode
    assert RefreshModeRequest(mode=mode).mode == mode


@pytest.mark.parametrize("mode", ["", "hourly", "Daily"])
def test_an_unknown_refresh_mode_is_refused(mode: str) -> None:
    with pytest.raises(ValidationError):
        status(refresh_mode=mode)
    with pytest.raises(ValidationError):
        RefreshModeRequest(mode=mode)  # type: ignore[arg-type]


@pytest.mark.parametrize("phase", ["prices", "profiles", "waiting"])
def test_the_phases(phase: str) -> None:
    assert status(phase=phase).phase == phase


def test_an_unknown_phase_is_refused() -> None:
    with pytest.raises(ValidationError):
        status(phase="done")


def test_a_status_error_is_limited_to_two_hundred_characters() -> None:
    status(error="e" * 200)
    with pytest.raises(ValidationError):
        status(error="e" * 201)


def test_a_status_keeps_its_completion_time() -> None:
    moment = datetime(2026, 3, 2, tzinfo=UTC)
    assert status(last_completed=moment).last_completed == moment


@pytest.mark.parametrize("missing", ["state", "done", "total", "ready", "refresh_mode"])
def test_the_core_parts_of_a_status_are_required(missing: str) -> None:
    data = {"state": "idle", "done": 0, "total": 0, "ready": 0, "refresh_mode": "daily"}
    del data[missing]
    with pytest.raises(ValidationError):
        ScreenerStatusResponse(**data)  # type: ignore[arg-type]


@pytest.mark.parametrize("threads", [0, 1, 4, 1024])
def test_a_thread_count_inside_the_range(threads: int) -> None:
    assert ThreadsRequest(threads=threads).threads == threads


@pytest.mark.parametrize("threads", [-1, 1025, "many", 1.5])
def test_a_thread_count_outside_the_range(threads: object) -> None:
    with pytest.raises(ValidationError):
        ThreadsRequest(threads=threads)  # type: ignore[arg-type]


def test_the_thread_count_is_required() -> None:
    with pytest.raises(ValidationError):
        ThreadsRequest()  # type: ignore[call-arg]


def test_a_ticker_request_link() -> None:
    TickerRequestResponse(url="u" * 3000)
    with pytest.raises(ValidationError):
        TickerRequestResponse(url="u" * 3001)
    with pytest.raises(ValidationError):
        TickerRequestResponse()  # type: ignore[call-arg]
