"""Checks that an installed equicast-metrics wheel loads and works.

The release build runs it on every wheel. It does not repeat the unit tests, which pull
requests already run on the source. It proves what they cannot: the compiled binary for this
platform and Python version imports and reports the version it was built as.

Usage: ``python scripts/wheel_smoke.py [--compiled]``. With ``--compiled`` it fails when the
loaded package is plain Python instead of the compiled binary.
"""

from __future__ import annotations

import importlib.metadata
import sys


def main() -> int:
    import equicast_metrics

    # Nuitka modules report __file__ as equicast_metrics/__init__.py, so check the loader instead.
    loader = type(equicast_metrics.__spec__.loader).__name__
    compiled = "nuitka" in loader.lower() or "Extension" in loader
    print(f"equicast_metrics {equicast_metrics.__version__} (loader: {loader})")
    if "--compiled" in sys.argv and not compiled:
        print("FAIL: the loaded package is not the compiled build", file=sys.stderr)
        return 1

    installed = importlib.metadata.version("equicast-metrics")
    if installed != equicast_metrics.__version__:
        print(f"FAIL: metadata says {installed}, the package says {equicast_metrics.__version__}")
        return 1

    frequency = equicast_metrics.DividendFrequency().calculate(4)
    if frequency != "Quarterly":
        print(f"FAIL: expected Quarterly, got {frequency!r}")
        return 1

    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
