from pathlib import Path

import _build_paths as paths
import _build_setup
import _build_sign
import _build_wheels
import pytest

from equicast_desktop import __version__


def test_version_is_the_package_version() -> None:
    assert paths._version() == __version__


@pytest.mark.parametrize(("text", "expected"), [("0.1.0", "0.1.0.0"), ("1.2.3rc4", "1.2.3.4")])
def test_numeric_version(text: str, expected: str) -> None:
    assert _build_setup._numeric_version(text) == expected


def test_uninstall_list_removes_files_then_deepest_folders(tmp_path: Path) -> None:
    app = tmp_path / "app"
    (app / "lib" / "sub").mkdir(parents=True)
    (app / "lib" / "sub" / "a$b").write_text("")

    text = _build_setup._write_files(app, tmp_path / "files.nsh").read_text(encoding="utf-8")

    lines = [line.strip().replace("/", "\\") for line in text.splitlines()[2:-1]]
    assert lines == [
        'Delete "$INSTDIR\\lib\\sub\\a$$b"',
        'RMDir "$INSTDIR\\lib\\sub"',
        'RMDir "$INSTDIR\\lib"',
    ]


def test_wheel_is_the_one_of_the_package(tmp_path: Path) -> None:
    (tmp_path / "equicast-0.1.0-py3-none-any.whl").write_text("")
    (tmp_path / "equicast_api-0.1.0-py3-none-any.whl").write_text("")

    assert _build_wheels._wheel(tmp_path, "equicast").name.startswith("equicast-")
    with pytest.raises(SystemExit, match="found 0"):
        _build_wheels._wheel(tmp_path, "equicast-desktop")


def test_signing_is_skipped_without_a_certificate(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("SIGN_PFX", raising=False)

    _build_sign._sign(tmp_path / "app.exe")

    assert "unsigned" in capsys.readouterr().out


def test_setup_passes_the_settings_to_nsis(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    commands: list[tuple[str, ...]] = []
    monkeypatch.setattr(paths, "_WORK", tmp_path / "work")
    monkeypatch.setattr(paths, "_run", lambda *c, **_: commands.append(tuple(map(str, c))))
    monkeypatch.setattr(_build_setup, "_find_makensis", lambda: "makensis")
    app = tmp_path / "app"
    app.mkdir()

    target = _build_setup._build_setup(app, tmp_path)

    assert target.name == f"equicast-desktop-{__version__}-windows-x64-setup.exe"
    assert "/DUI_EXE=equicast.exe" in commands[0]
    assert "/DINSTALL_DIR=ColdSoft Technologies\\equiCast" in commands[0]


@pytest.mark.parametrize("key", ["nsi", "licence", "eula", "icon", "header-image", "welcome-image"])
def test_installer_files_exist(key: str) -> None:
    assert (paths._ROOT / paths._settings()["setup"][key]).is_file()
