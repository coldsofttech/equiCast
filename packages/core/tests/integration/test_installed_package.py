from __future__ import annotations

import subprocess
import sys

import equicast


def test_package_imports_in_fresh_interpreter() -> None:
    result = subprocess.run(
        [sys.executable, "-c", "import equicast; print(equicast.__version__)"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == equicast.__version__
