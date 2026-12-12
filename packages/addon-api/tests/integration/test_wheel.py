from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path

import pytest


@pytest.mark.integration
def test_built_wheel_is_pure_python_with_no_dependencies(tmp_path: Path) -> None:
    package = Path(__file__).parents[2]
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(tmp_path), str(package)], check=True)
    (wheel,) = tmp_path.glob("*.whl")

    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        (metadata,) = (name for name in names if name.endswith(".dist-info/METADATA"))
        text = archive.read(metadata).decode("utf-8")

    assert wheel.name.endswith("-py3-none-any.whl")
    assert "equicast_addon_api/py.typed" in names
    assert "Requires-Dist" not in text
