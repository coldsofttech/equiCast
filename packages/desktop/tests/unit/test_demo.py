"""``--demo`` keeps everything in a folder that goes away."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

from equicast_desktop import __main__ as ui_main
from equicast_desktop import _app
from equicast_desktop._demo import _demo_data

if TYPE_CHECKING:
    from pathlib import Path


def test_the_data_folder_is_temporary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    with _demo_data() as folder:
        assert os.environ["LOCALAPPDATA"] == str(folder) != str(tmp_path)
        (folder / "equiCast.db").write_text("x")

    assert os.environ["LOCALAPPDATA"] == str(tmp_path)
    assert not folder.exists()


def test_the_flag_runs_the_app_on_the_temporary_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    seen: list[tuple[object, bool]] = []

    def run(**kwargs: object) -> None:
        seen.append((kwargs["demo"], os.environ["LOCALAPPDATA"] == str(tmp_path)))

    monkeypatch.setattr(_app, "_run_ui", run)

    assert ui_main.main(["--demo"]) == 0
    assert seen == [(True, False)]


def test_a_license_cannot_be_activated_in_demo_mode() -> None:
    with pytest.raises(SystemExit):
        ui_main.main(["--demo", "--activate-license", "license.lic"])
