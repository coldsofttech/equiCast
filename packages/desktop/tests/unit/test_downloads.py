"""Hiding the webview's Downloads popup."""

import sys
from types import ModuleType, SimpleNamespace

import pytest

from equicast_desktop._downloads import _hide_download_popup

_MODULE = "webview.platforms.edgechromium"


def test_downloads_are_marked_handled_and_still_saved(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[bool] = []

    class EdgeChrome:
        def on_download_starting(self, sender: object, args: SimpleNamespace) -> None:
            calls.append(args.Handled)

    module = ModuleType(_MODULE)
    module.EdgeChrome = EdgeChrome  # type: ignore[attr-defined]
    for name in ("webview", "webview.platforms"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    monkeypatch.setitem(sys.modules, _MODULE, module)

    _hide_download_popup()
    _hide_download_popup()
    EdgeChrome().on_download_starting(None, SimpleNamespace(Handled=False))

    assert calls == [True]


def test_missing_pywebview_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, _MODULE, None)

    _hide_download_popup()
