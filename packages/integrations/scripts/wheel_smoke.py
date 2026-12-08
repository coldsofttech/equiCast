"""Checks that an installed equicast-integrations wheel loads and works.

The release build runs it on every wheel. It does not repeat the unit tests, which pull
requests already run on the source. It proves what they cannot: the compiled binary for this
platform and Python version imports and reports the version it was built as.

Usage: ``python scripts/wheel_smoke.py [--compiled]``. With ``--compiled`` it fails when the
loaded package is plain Python instead of the compiled binary.
"""

from __future__ import annotations

import importlib.metadata
import io
import sys


def main() -> int:
    import equicast_integrations

    # Nuitka modules report __file__ as equicast_integrations/__init__.py, so check the loader.
    loader = type(equicast_integrations.__spec__.loader).__name__
    compiled = "nuitka" in loader.lower() or "Extension" in loader
    print(f"equicast_integrations {equicast_integrations.__version__} (loader: {loader})")
    if "--compiled" in sys.argv and not compiled:
        print("FAIL: the loaded package is not the compiled build", file=sys.stderr)
        return 1

    installed = importlib.metadata.version("equicast-integrations")
    if installed != equicast_integrations.__version__:
        print(
            f"FAIL: metadata says {installed}, the package says {equicast_integrations.__version__}"
        )
        return 1

    result = equicast_integrations.PROVIDERS["average_price"].parse(
        io.BytesIO(b"ticker,no_of_shares,average_price\nAAPL,2,100\n")
    )
    if [row.ticker for row in result.rows] != ["AAPL"]:
        print(f"FAIL: expected AAPL, got {result!r}")
        return 1

    # Reading this needs both .toml settings files, so it proves they are in the wheel.
    result = equicast_integrations.parse_trading212(
        io.BytesIO(
            b"Action,Time,Ticker,No. of shares,Price / share,Currency (Price / share),"
            b"Exchange rate,ID\nMarket buy,2023-01-05,VOD,1,10,GBX,1,A1\n"
        )
    )
    if [(row.ticker, row.currency) for row in result.rows] != [("VOD", "GBp")]:
        print(f"FAIL: expected VOD in GBp, got {result!r}")
        return 1

    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
