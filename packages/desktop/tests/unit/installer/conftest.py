"""Make the build scripts and the spec's helpers importable; they are not part of the package."""

import sys
from pathlib import Path

_DESKTOP = Path(__file__).resolve().parents[3]
for _folder in ("scripts", "installer/pyinstaller"):
    sys.path.insert(0, str(_DESKTOP / _folder))
