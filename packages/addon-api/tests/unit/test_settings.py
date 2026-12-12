from __future__ import annotations

import stat
import sys
from pathlib import Path

import pytest

from equicast_addon_api import JsonSettings


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "license" / "licensing.json"


def test_missing_file_reads_as_empty_and_is_not_created(path: Path) -> None:
    settings = JsonSettings(path)
    settings.reset("license")

    assert settings.get("license", "none") == "none"
    assert not path.parent.exists()


def test_set_get_and_reset(path: Path) -> None:
    settings = JsonSettings(path)
    settings.set("license", "token")
    settings.set("other", 1)
    assert settings.get("license") == "token"

    settings.reset("license")
    settings.reset("license")

    assert settings.get("license") is None
    assert settings.get("other") == 1
    assert not list(path.parent.glob("*.tmp"))


@pytest.mark.parametrize("content", [b"{not json", b"[1, 2]", b"\xff\xfe"])
def test_damaged_file_is_backed_up(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True)
    path.write_bytes(content)
    settings = JsonSettings(path)
    assert settings.get("license") is None

    settings.set("license", "token")

    assert settings.get("license") == "token"
    assert path.with_name("licensing.json.bak").read_bytes() == content


def test_unserialisable_value_leaves_the_file_alone(path: Path) -> None:
    settings = JsonSettings(path)
    settings.set("license", "token")

    with pytest.raises(TypeError):
        settings.set("license", object())

    assert settings.get("license") == "token"


def _assert_owner_only(path: Path) -> None:
    if sys.platform != "win32":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        return
    import subprocess

    listing = subprocess.run(["icacls", str(path)], capture_output=True, check=True, text=True)
    assert listing.stdout.count(":(") == 1
    assert "(I)" not in listing.stdout


def test_file_is_owner_only(path: Path) -> None:
    JsonSettings(path).set("license", "token")

    _assert_owner_only(path)


def test_backup_is_owner_only(path: Path) -> None:
    path.parent.mkdir(parents=True)
    path.write_bytes(b"{not json")
    path.chmod(0o644)

    JsonSettings(path).set("license", "token")

    _assert_owner_only(path.with_name("licensing.json.bak"))
