"""Checks that an installed equicast-screener wheel loads and works.

The release build runs it on every wheel.

It does not repeat the unit tests, which pull requests already run on the source. It proves what
they cannot: the compiled binary for this platform and Python version imports, reports the version
it was built as, ships its settings, migrations and listings, and stores and screens a security in
a throwaway database.

Usage: ``python scripts/wheel_smoke.py [--compiled]``. With ``--compiled`` it fails when the
loaded package is plain Python instead of the compiled binary.
"""

from __future__ import annotations

import importlib.metadata
import sys
import tempfile
from pathlib import Path


def main() -> int:
    import equicast_screener

    # Nuitka modules report __file__ as equicast_screener/__init__.py, so check the loader instead.
    loader = type(equicast_screener.__spec__.loader).__name__
    compiled = "nuitka" in loader.lower() or "Extension" in loader
    print(
        f"equicast-screener {equicast_screener.__version__} "
        f"from {equicast_screener.__file__} (loader: {loader})"
    )
    if "--compiled" in sys.argv and not compiled:
        print("FAIL: the loaded package is not the compiled build", file=sys.stderr)
        return 1

    installed = importlib.metadata.version("equicast-screener")
    if installed != equicast_screener.__version__:
        print(f"FAIL: metadata says {installed}, the package says {equicast_screener.__version__}")
        return 1

    from equicast_screener._config import _settings
    from equicast_screener._sync._helpers import _all_listings

    if not _settings():
        print("FAIL: the shipped settings are empty")
        return 1
    if not any(True for _ in _all_listings()):
        print("FAIL: no listings are shipped")
        return 1

    with tempfile.TemporaryDirectory() as folder:
        store = equicast_screener.ScreenerStore(Path(folder) / "smoke.db")
        listing = equicast_screener.Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")
        if store._sync_listings([listing]) != 1:
            print("FAIL: the listing was not stored")
            return 1
        if store._counts() != (1, 0):
            print(f"FAIL: expected one security without figures, got {store._counts()}")
            return 1
        page = store.query(equicast_screener.ScreenFilter())
        if page.total != 0:
            print("FAIL: a security without figures was screened")
            return 1
        if [row.symbol for row in store.search("apple", 5)] != ["AAPL"]:
            print("FAIL: the stored security was not found by name")
            return 1

    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
