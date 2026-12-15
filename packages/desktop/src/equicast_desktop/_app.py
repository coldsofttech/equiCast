"""Wire Cornea Shell to ``equicast_api``. It holds no business logic.

Cornea serves the built frontend, gates every mounted router behind its session cookie and
registers the native actions. It never prints or exits; the CLI shows errors and picks exit codes.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from collections.abc import Callable
    from logging import LogRecord

    from cornea import Shell
    from fastapi import APIRouter, FastAPI

    class _Api(Protocol):
        """What the shell needs of the API that ``equicast_api.embedded_api`` yields."""

        @property
        def router(self) -> APIRouter: ...

        def install(self, app: FastAPI) -> None: ...


def _app_info() -> dict[str, str]:
    """Native action ``app_info``: what the page may ask the app about itself."""
    from equicast_desktop import __version__
    from equicast_desktop._settings import _TITLE

    return {"name": _TITLE, "version": __version__}


def _use_installed_addons() -> None:
    """In the installed app, also load add-ons from ``addons/``, beside ``lib/``."""
    if getattr(sys, "frozen", False):
        from pathlib import Path

        from equicast import use_addons_dir

        use_addons_dir(Path(sys.executable).parent / "addons")


def _keep_log_record(record: LogRecord) -> bool:
    """Drop ``asyncio``'s error for a connection the webview reset while it was closing."""
    error = record.exc_info[1] if record.exc_info else None
    return not (
        isinstance(error, ConnectionResetError) and "_call_connection_lost" in record.getMessage()
    )


def _quiet_connection_reset() -> None:
    """Filter the harmless error Windows' event loop logs as the window closes."""
    import logging

    # Adding the same function again has no effect.
    logging.getLogger("asyncio").addFilter(_keep_log_record)


def _build_shell(api: _Api, *, dev: bool = False, window: bool = True) -> Shell:
    """Build the Cornea shell.

    Args:
        api: The API to serve, from ``equicast_api.embedded_api``.
        dev: Start Vite (``npm run dev``) and show it through Cornea for hot reload.
        window: Open a native window. ``False`` only serves, so a browser can be used.

    Raises:
        _UiUnavailableError: If Cornea is not installed.
    """
    try:
        from cornea import DEV_CSP, App, Loading, Process, Security, Shell, Static, Window
    except ImportError as exc:
        from equicast_desktop._errors import _UiUnavailableError

        raise _UiUnavailableError("The UI needs the 'cornea-shell' package.") from exc

    from equicast_desktop import _settings as config

    source: Any
    security = Security()
    if dev:
        source = Process(config._DEV_COMMAND, url=config._DEV_URL, cwd=config._UI_DIR, mode="proxy")
        security = Security(csp=DEV_CSP)
    else:
        # Cornea cannot look inside a compiled package, so the compiled build gets the folder.
        source = (
            Static(config._ASSETS_DIR)
            if config._ASSETS_DIR.is_dir()
            else Static(package="equicast_desktop", package_path=config._ASSETS_PATH)
        )

    icon = config._ICON if config._ICON.is_file() else None
    shell = Shell(
        source,
        routers=[api.router],
        security=security,
        window=(
            # Downloads let the app save files, such as an exported picture; Windows asks where.
            Window(title=config._TITLE, size=config._WINDOW_SIZE, icon=icon, downloads=True)
            if window
            else None
        ),
        identity=App(id=config._APP_ID),
        loading=Loading(title=config._TITLE, **config._LOADING),
    )
    api.install(shell.app)
    shell.action("app_info")(_app_info)
    return shell


def _run_ui(
    *,
    dev: bool = False,
    window: bool = True,
    on_ready: Callable[[str], None] | None = None,
    demo: bool = False,
) -> None:
    """Build the shell and run it until the window closes (or, without a window, until stopped).

    Args:
        dev: See ``_build_shell``.
        window: See ``_build_shell``.
        demo: Leave out the installed add-ons, as a clean install would have none.
        on_ready: Called once with a JSON line holding the address, which carries the one-time
            start-up token. Use it to show the address when there is no window.

    Raises:
        _UiUnavailableError: If the UI needs Windows, or Cornea is not installed.
    """
    if sys.platform != "win32":
        from equicast_desktop._errors import _UiUnavailableError

        raise _UiUnavailableError("The UI needs Windows. The CLI and API work on every system.")

    from equicast_api import embedded_api

    if not demo:
        _use_installed_addons()
    _quiet_connection_reset()
    if window:
        from equicast_desktop._downloads import _hide_download_popup

        _hide_download_popup()
    with embedded_api() as api:
        shell = _build_shell(api, dev=dev, window=window)
        if on_ready is None:
            shell.run()
            return
        from cornea import ready_line

        shell.run(on_ready=lambda ready: on_ready(ready_line(ready)))
