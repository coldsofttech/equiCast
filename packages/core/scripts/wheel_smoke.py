"""Checks that an installed equicast wheel loads and works. The release build runs it on each wheel.

It does not repeat the unit tests, which pull requests already run on the source. It proves what
they cannot: the compiled binary for this platform and Python version imports, reports the version
it was built as, loads the four bundled packages, and registers and signs in a user in a
throwaway database.

Usage: ``python scripts/wheel_smoke.py [--compiled]``. With ``--compiled`` it fails when the
loaded package is plain Python instead of the compiled binary.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import sys
import tempfile
from pathlib import Path

# The packages the wheel bundles, which must load from it and share its version.
_BUNDLED = (
    "equicast_integrations",
    "equicast_market",
    "equicast_metrics",
    "equicast_screener",
)


def main() -> int:
    import equicast

    # Nuitka modules report __file__ as equicast/__init__.py, so check the loader instead.
    loader = type(equicast.__spec__.loader).__name__
    compiled = "nuitka" in loader.lower() or "Extension" in loader
    print(f"equicast {equicast.__version__} from {equicast.__file__} (loader: {loader})")
    if "--compiled" in sys.argv and not compiled:
        print("FAIL: the loaded package is not the compiled build", file=sys.stderr)
        return 1

    for name in _BUNDLED:
        module = importlib.import_module(name)
        loader = type(module.__spec__.loader).__name__
        if "--compiled" in sys.argv and not ("nuitka" in loader.lower() or "Extension" in loader):
            print(f"FAIL: {name} is not the compiled build", file=sys.stderr)
            return 1
        if module.__version__ != equicast.__version__:
            print(f"FAIL: {name} is {module.__version__}, equicast is {equicast.__version__}")
            return 1
        print(f"{name} {module.__version__} bundled")

    installed = importlib.metadata.version("equicast")
    if installed != equicast.__version__:
        print(f"FAIL: metadata says {installed}, the package says {equicast.__version__}")
        return 1

    with tempfile.TemporaryDirectory() as folder:
        app = equicast.EquiCast(Path(folder) / "smoke.db")
        app.register("ada", "correct horse")
        user = app.login("ADA", "correct horse").user
        if user.username != "ada":
            print(f"FAIL: expected user ada, got {user!r}")
            return 1
        try:
            app.login("ada", "wrong password")
        except equicast.InvalidCredentialsError:
            pass
        else:
            print("FAIL: a wrong password was accepted")
            return 1

    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
