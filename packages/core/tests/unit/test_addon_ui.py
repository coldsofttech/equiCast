from pathlib import Path
from typing import Any

import pytest

import equicast
from equicast._addons import _loader as _addons


class _Addon:
    def __init__(self, folder: Path, contract: int = 1) -> None:
        self.spec = {
            "contract": contract,
            "folder": str(folder),
            "script": "index.js",
            "slots": ["settings"],
        }

    def ui(self) -> dict[str, Any]:
        return self.spec


class _Unlicensed:
    def ui(self) -> dict[str, Any]:
        raise PermissionError


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    built = tmp_path / "ui"
    built.mkdir()
    (built / "index.js").write_text("export const contract = 1;")
    (tmp_path / "secret.js").write_text("")
    return built


def _install(monkeypatch: pytest.MonkeyPatch, **addons: Any) -> None:
    monkeypatch.setattr(_addons, "_load_addons", lambda: addons)


def test_only_licensed_screens_of_this_contract_are_listed(
    monkeypatch: pytest.MonkeyPatch, folder: Path
) -> None:
    _install(
        monkeypatch,
        good=_Addon(folder),
        newer=_Addon(folder, contract=2),
        locked=_Unlicensed(),
        plain=object(),
    )

    assert [ui.name for ui in equicast.addon_ui()] == ["good"]


def test_files_stay_inside_the_folder(monkeypatch: pytest.MonkeyPatch, folder: Path) -> None:
    _install(monkeypatch, good=_Addon(folder))

    assert equicast.addon_ui_file("good", "index.js") == (folder / "index.js").resolve()
    assert equicast.addon_ui_file("good", "../secret.js") is None
    assert equicast.addon_ui_file("good", "missing.js") is None
    assert equicast.addon_ui_file("other", "index.js") is None


def test_heatmap_insights_need_the_addon(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch)

    assert equicast.heatmap_insights(["AAA"], lambda _: {}, list, len) is None
