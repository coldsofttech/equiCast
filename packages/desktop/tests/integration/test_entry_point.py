import subprocess
import sys

import pytest

from equicast_desktop import __version__

pytestmark = pytest.mark.integration


def test_module_entry_point_reports_its_version() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "equicast_desktop", "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == f"equicast-desktop {__version__}"


@pytest.mark.skipif(sys.platform == "win32", reason="the window is available on Windows")
def test_other_systems_exit_with_a_short_error() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "equicast_desktop", "--no-window"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 1
    assert "The UI needs Windows" in result.stderr
