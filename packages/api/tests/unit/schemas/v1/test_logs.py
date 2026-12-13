import pytest
from pydantic import ValidationError

from equicast_api._config import MAX_MESSAGE, MAX_SOURCE, MAX_STACK
from equicast_api._schemas._v1 import _logs as logs
from equicast_api._schemas._v1._logs import (
    LogEntryRequest,
    LogLevelRequest,
    LogLevelResponse,
)


def test_the_limits() -> None:
    assert (MAX_MESSAGE, MAX_STACK, MAX_SOURCE) == (2_000, 8_000, 200)


@pytest.mark.parametrize("level", ["WARNING", "ERROR", "CRITICAL"])
def test_an_entry_accepts_warning_and_above(level: str) -> None:
    assert LogEntryRequest(level=level, message="m").level == level  # type: ignore[arg-type]


@pytest.mark.parametrize("level", ["INFO", "DEBUG", "warning", "", "FATAL"])
def test_an_entry_refuses_lower_or_unknown_levels(level: str) -> None:
    with pytest.raises(ValidationError):
        LogEntryRequest(level=level, message="m")  # type: ignore[arg-type]


def test_an_entry_needs_a_non_empty_message() -> None:
    with pytest.raises(ValidationError):
        LogEntryRequest(level="ERROR", message="")
    with pytest.raises(ValidationError):
        LogEntryRequest(level="ERROR")  # type: ignore[call-arg]


def test_source_and_stack_are_optional() -> None:
    entry = LogEntryRequest(level="ERROR", message="m")
    assert (entry.source, entry.stack) == (None, None)


@pytest.mark.parametrize(
    ("field", "limit"), [("message", MAX_MESSAGE), ("source", MAX_SOURCE), ("stack", MAX_STACK)]
)
def test_each_text_is_limited(field: str, limit: int) -> None:
    base = {"level": "ERROR", "message": "m"}
    LogEntryRequest(**{**base, field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        LogEntryRequest(**{**base, field: "x" * (limit + 1)})  # type: ignore[arg-type]


@pytest.mark.parametrize("level", ["WARNING", "INFO", "DEBUG"])
def test_the_level_request_accepts_the_three_levels(level: str) -> None:
    assert LogLevelRequest(level=level).level == level  # type: ignore[arg-type]


@pytest.mark.parametrize("level", ["ERROR", "TRACE", "info", ""])
def test_the_level_request_refuses_others(level: str) -> None:
    with pytest.raises(ValidationError):
        LogLevelRequest(level=level)  # type: ignore[arg-type]


def test_the_level_response_lists_the_choices() -> None:
    body = LogLevelResponse(level="INFO", levels=["WARNING", "INFO", "DEBUG"])
    assert body.model_dump() == {"level": "INFO", "levels": ["WARNING", "INFO", "DEBUG"]}
    with pytest.raises(ValidationError):
        LogLevelResponse(level="ERROR", levels=[])  # type: ignore[arg-type]


def test_the_module_exposes_the_models() -> None:
    assert logs.LogEntryRequest is LogEntryRequest
