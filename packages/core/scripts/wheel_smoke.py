"""Checks that an installed equicast wheel loads and works. The release build runs it on every wheel.

It does not repeat the unit tests, which pull requests already run on the source. It proves what
they cannot: the compiled binary for this platform and Python version imports, reports the version
it was built as, and registers and signs in a user in a throwaway database.

Usage: ``python scripts/wheel_smoke.py [--compiled]``. With ``--compiled`` it fails when the
loaded package is plain Python instead of the compiled binary.
"""

from __future__ import annotations

import importlib.metadata
import sys
import tempfile
from pathlib import Path


def main() -> int:
    import equicast

    # Nuitka modules report __file__ as equicast/__init__.py, so check the loader instead.
    loader = type(equicast.__spec__.loader).__name__
    compiled = "nuitka" in loader.lower() or "Extension" in loader
    print(f"equicast {equicast.__version__} from {equicast.__file__} (loader: {loader})")
    if "--compiled" in sys.argv and not compiled:
        print("FAIL: the loaded package is not the compiled build", file=sys.stderr)
        return 1

    installed = importlib.metadata.version("equicast")
    if installed != equicast.__version__:
        print(f"FAIL: metadata says {installed}, the package says {equicast.__version__}")
        return 1

    with tempfile.TemporaryDirectory() as folder:
        store = equicast.UserStore(Path(folder) / "smoke.db")
        store.register("ada", "correct horse")
        user = store.authenticate("ADA", "correct horse")
        if user.username != "ada":
            print(f"FAIL: expected user ada, got {user!r}")
            return 1
        try:
            store.authenticate("ada", "wrong password")
        except equicast.InvalidCredentialsError:
            pass
        else:
            print("FAIL: a wrong password was accepted")
            return 1

    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
