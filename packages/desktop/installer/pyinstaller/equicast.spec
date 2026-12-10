# PyInstaller spec for the desktop window, in one folder.
#
#   equicast.exe   the window (no console)
#   lib/           the Python runtime and the dependencies
#
# One-folder build on purpose (no one-file build). It freezes the compiled wheels of equicast,
# equicast-api and equicast-desktop, so run it with the interpreter of the environment they are
# installed in; packages/desktop/scripts/build.py sets that up.

import re
import sys
import tomllib
from importlib import metadata
from pathlib import Path

from PyInstaller.building.api import COLLECT, EXE, PYZ
from PyInstaller.building.build_main import Analysis
from PyInstaller.config import CONF
from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

sys.path.insert(0, SPECPATH)

from _freeze_files import (
    _compile_sources,
    _package_data,
    _third_party_licences,
    _without_dist_info,
)
from _freeze_modules import _stdlib_modules, _third_party_modules

INSTALLER = Path(SPECPATH).parent
ROOT = INSTALLER.parents[2]
PACKAGE = "equicast_desktop"
SETTINGS = tomllib.loads((INSTALLER / "build.toml").read_text(encoding="utf-8"))
FREEZE = SETTINGS["freeze"]
NAME = FREEZE["name"]
EXCLUDES = FREEZE["excludes"]
WORK = Path(CONF["workpath"])


def version_info(version):
    """Windows file properties (Explorer > Properties > Details)."""
    numbers = [int(n) for n in re.findall(r"\d+", version)[:4]]
    numbers = tuple(numbers + [0] * (4 - len(numbers)))
    strings = {
        "CompanyName": FREEZE["publisher"],
        "FileDescription": FREEZE["title"],
        "FileVersion": version,
        "ProductName": FREEZE["title"],
        "ProductVersion": version,
        "LegalCopyright": f"Apache-2.0. {FREEZE['publisher']}",
    }
    return VSVersionInfo(
        ffi=FixedFileInfo(
            filevers=numbers, prodvers=numbers, mask=0x3F, flags=0x0, OS=0x40004,
            fileType=0x1, subtype=0x0, date=(0, 0),
        ),  # fmt: skip
        kids=[
            StringFileInfo(
                [StringTable("040904B0", [StringStruct(k, v) for k, v in strings.items()])]
            ),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )


def wanted(module):
    """Whether a hidden import belongs in the app: not excluded and not a library's own tests."""
    parts = module.split(".")
    return parts[0] not in EXCLUDES and "tests" not in parts


datas, binaries, hiddenimports = [], [], []
for module in FREEZE["collect"]:
    module_datas, module_binaries, module_hidden = collect_all(module)
    datas += module_datas
    binaries += module_binaries
    hiddenimports += module_hidden
for distribution in FREEZE["metadata"]:
    datas += copy_metadata(distribution)

# Each of our packages is one compiled file, so PyInstaller cannot list its files; the wheel can.
ours = _package_data(FREEZE["compiled"])
if not any(Path(folder).parts[:2] == (PACKAGE, "assets") for _, folder in ours):
    raise SystemExit("equicast-desktop ships no front end in assets/; build it before the wheel.")
datas += ours

hiddenimports += ["equicast", "equicast_api", PACKAGE, *FREEZE["hidden-imports"]]
hiddenimports += _stdlib_modules(ROOT / folder for folder in FREEZE["sources"])
for module in _third_party_modules(FREEZE["compiled"]):
    if module not in EXCLUDES:
        hiddenimports += collect_submodules(module, filter=wanted)

entry = WORK / "entry_equicast.py"
entry.parent.mkdir(parents=True, exist_ok=True)
entry.write_text(
    "import multiprocessing\n"
    f"from {PACKAGE}.__main__ import main\n\n"
    'if __name__ == "__main__":\n'
    "    multiprocessing.freeze_support()\n"
    "    raise SystemExit(main())\n",
    encoding="utf-8",
)

analysis = Analysis(
    [str(entry)],
    binaries=binaries,
    datas=datas,
    hiddenimports=[m for m in hiddenimports if wanted(m)],
    excludes=EXCLUDES,
    noarchive=False,
)
analysis.datas = _compile_sources(analysis.datas, FREEZE["compile"], WORK)
licences = _third_party_licences(analysis.datas, WORK)
analysis.datas = _without_dist_info(analysis.datas)
analysis.binaries = _without_dist_info(analysis.binaries)
exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    [],
    exclude_binaries=True,
    name=NAME,
    console=False,
    icon=str(ROOT / SETTINGS["setup"]["icon"]),
    version=version_info(metadata.version("equicast-desktop")),
    upx=False,
    # Everything but the executable goes in lib/ (COLLECT follows the EXE).
    contents_directory="lib",
)
COLLECT(exe, analysis.binaries, [*analysis.datas, licences], name=NAME, upx=False)
