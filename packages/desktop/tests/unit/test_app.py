"""The window is mocked: Cornea's ``Shell`` is replaced, so no WebView2 is needed."""

import sys
from pathlib import Path

import cornea
import pytest

from equicast_desktop import __version__, _app, _settings
from equicast_desktop._errors import _UiUnavailableError
from tests.unit.fakes import FakeApi, FakeShell


def test_missing_cornea_gets_a_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "cornea", None)

    with pytest.raises(_UiUnavailableError, match="cornea-shell"):
        _app._build_shell(FakeApi())


def test_static_mode_serves_the_bundled_frontend(shell_on_windows: type[FakeShell]) -> None:
    _app._build_shell(FakeApi())

    shell = shell_on_windows.instances[0]
    assert isinstance(shell.source, cornea.Static)
    assert shell.options["window"].title == _settings._TITLE
    assert shell.options["security"].csp == cornea.Security().csp
    assert shell.options["identity"].id == _settings._APP_ID


def test_dev_mode_starts_vite_through_cornea(shell_on_windows: type[FakeShell]) -> None:
    _app._build_shell(FakeApi(), dev=True)

    shell = shell_on_windows.instances[0]
    assert isinstance(shell.source, cornea.Process)
    assert shell.source.command == _settings._DEV_COMMAND
    assert shell.source.mode == "proxy"
    assert shell.options["security"].csp == cornea.DEV_CSP


def test_the_api_is_mounted_and_installed(shell_on_windows: type[FakeShell]) -> None:
    api = FakeApi()

    _app._build_shell(api)

    shell = shell_on_windows.instances[0]
    assert shell.options["routers"] == [api.router]
    assert api.installed == [shell.app]


def test_window_uses_the_configured_size_and_icon(
    shell_on_windows: type[FakeShell], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    icon = tmp_path / "icon.png"
    icon.write_bytes(b"png")
    monkeypatch.setattr(_settings, "_ICON", icon)

    _app._build_shell(FakeApi())

    window = shell_on_windows.instances[0].options["window"]
    assert (window.title, window.icon) == (_settings._TITLE, icon)
    assert window.size == _settings._WINDOW_SIZE


def test_window_has_no_icon_when_the_file_is_missing(
    shell_on_windows: type[FakeShell], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(_settings, "_ICON", tmp_path / "missing.png")

    _app._build_shell(FakeApi())

    assert shell_on_windows.instances[0].options["window"].icon is None


def test_no_window_means_no_window_object(shell_on_windows: type[FakeShell]) -> None:
    _app._build_shell(FakeApi(), window=False)

    assert shell_on_windows.instances[0].options["window"] is None


def test_native_action_is_registered(shell_on_windows: type[FakeShell]) -> None:
    _app._build_shell(FakeApi())

    action = shell_on_windows.instances[0].actions["app_info"]
    assert action() == {"name": _settings._TITLE, "version": __version__}
