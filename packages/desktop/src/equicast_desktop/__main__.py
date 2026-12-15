"""Start the UI with ``equicast-desktop`` or ``python -m equicast_desktop``.

This is the one place in ``equicast_desktop`` that shows output and sets the exit code, so the
rest of the package stays free of both and the UI executable can be built from ``main``.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from equicast_desktop import __version__

if TYPE_CHECKING:
    from collections.abc import Sequence


def _show_ready(line: str) -> None:
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def _attach_streams() -> None:
    """Use the output a caller redirected, which the installed (windowed) exe does not open."""
    for name, number in (("stdout", 1), ("stderr", 2)):
        if getattr(sys, name) is None:
            import contextlib

            with contextlib.suppress(OSError):
                setattr(sys, name, open(number, "w", encoding="utf-8", closefd=False))  # noqa: SIM115


def main(argv: Sequence[str] | None = None) -> int:
    """Run the UI and return the exit code."""
    import argparse

    from equicast_desktop._app import _run_ui
    from equicast_desktop._errors import _UiUnavailableError

    _attach_streams()
    parser = argparse.ArgumentParser(prog="equicast-desktop", description="Open the app.")
    parser.add_argument("--version", action="version", version=f"equicast-desktop {__version__}")
    parser.add_argument(
        "--dev", action="store_true", help="run the Vite dev server for hot reload (needs Node)"
    )
    parser.add_argument(
        "--no-window",
        "--browser-mode",
        dest="no_window",
        action="store_true",
        help="only serve and print the address, so it can be pasted into a browser",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="start empty and unlicensed, with data in a temporary folder that is deleted on exit",
    )
    parser.add_argument(
        "--activate-license",
        metavar="FILE",
        help="check a license file, activate it and exit (exit code 1 if it is not valid)",
    )
    args = parser.parse_args(argv)
    if args.demo and args.activate_license is not None:
        parser.error("--activate-license cannot be used with --demo")
    if args.activate_license is not None:
        from equicast_desktop._license_cli import _activate_license

        activated, message = _activate_license(args.activate_license)
        stream = sys.stdout if activated else sys.stderr
        if stream is not None:
            stream.write(message + "\n")
            stream.flush()
        return 0 if activated else 1
    from contextlib import nullcontext

    from equicast_desktop._demo import _demo_data

    try:
        with _demo_data() if args.demo else nullcontext():
            _run_ui(
                dev=args.dev,
                window=not args.no_window,
                on_ready=_show_ready if args.no_window else None,
                demo=args.demo,
            )
    except _UiUnavailableError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
