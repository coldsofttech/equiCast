import sys
from collections.abc import Iterator
from contextlib import contextmanager

import pytest

import equicast_api
from equicast_desktop import _app
from equicast_desktop._errors import _UiUnavailableError
from tests.unit.fakes import FakeApi, FakeShell


@pytest.fixture
def events(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    events: list[str] = []

    @contextmanager
    def fake_api() -> Iterator[FakeApi]:
        events.append("api started")
        try:
            yield FakeApi()
        finally:
            events.append("api stopped")

    monkeypatch.setattr(equicast_api, "embedded_api", fake_api, raising=False)
    return events


def test_other_systems_get_a_clear_error(
    monkeypatch: pytest.MonkeyPatch, events: list[str]
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")

    with pytest.raises(_UiUnavailableError, match="Windows"):
        _app._run_ui()

    assert events == []


def test_the_api_lives_as_long_as_the_window(
    shell_on_windows: type[FakeShell], events: list[str]
) -> None:
    _app._run_ui()

    assert shell_on_windows.instances[0].run_kwargs == {}
    assert events == ["api started", "api stopped"]


def test_run_passes_the_ready_line_to_the_callback(
    shell_on_windows: type[FakeShell], events: list[str]
) -> None:
    lines: list[str] = []

    _app._run_ui(window=False, on_ready=lines.append)

    on_ready = shell_on_windows.instances[0].run_kwargs["on_ready"]  # type: ignore[index]
    assert callable(on_ready)
