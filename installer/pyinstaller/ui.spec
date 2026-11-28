# PyInstaller spec for the desktop UI. Windows only.
#
# One executable, with its dependencies in lib/ (the Python runtime and every dependency):
#
#   equicast-desktop.exe    the desktop window (no console); the React frontend (equicast_desktop/ui/dist)
#                     is frozen into lib/
#
# One-folder build on purpose (no one-file build). Names, version and icon: see common.py. Build the frontend first (npm ci && npm run build in packages/desktop/src/equicast_desktop/ui):
#   uv sync --group installer
#   uv run pyinstaller installer/pyinstaller/ui.spec --noconfirm \
#       --distpath build/installer --workpath build/installer-work/ui

import sys
from pathlib import Path

sys.path.insert(0, str(Path(SPECPATH)))
import common  # noqa: E402

window = common.ui_dependencies()
ui_a, ui_exe = common.executable(
    common.UI_SCRIPT,
    common.cli_dependencies(),
    shared=[window],
    excludes=common.EXCLUDES,
    console=False,
)

coll = COLLECT(
    ui_exe, ui_a.binaries, ui_a.datas,
    name=common.UI_SCRIPT,
    upx=False,
)  # fmt: skip
