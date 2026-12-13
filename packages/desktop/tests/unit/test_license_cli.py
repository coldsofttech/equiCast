from pathlib import Path

import equicast
import pytest

from equicast_desktop import __main__ as ui_main


def test_a_license_file_is_activated(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tokens: list[str] = []
    monkeypatch.setattr(equicast, "set_license", tokens.append, raising=False)
    license_file = tmp_path / "pro.eclic"
    license_file.write_text("token\n", encoding="utf-8-sig")

    assert ui_main.main(["--activate-license", str(license_file)]) == 0
    assert tokens == ["token"]
    assert capsys.readouterr().out == "License activated.\n"


def test_a_refused_license_reports_why(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def refuse(token: str) -> None:
        raise ValueError("That license has expired.")

    monkeypatch.setattr(equicast, "set_license", refuse, raising=False)
    license_file = tmp_path / "old.eclic"
    license_file.write_text("token", encoding="utf-8")

    assert ui_main.main(["--activate-license", str(license_file)]) == 1
    assert capsys.readouterr().err == "That license has expired.\n"


def test_a_missing_file_fails(tmp_path: Path) -> None:
    assert ui_main.main(["--activate-license", str(tmp_path / "none.eclic")]) == 1
