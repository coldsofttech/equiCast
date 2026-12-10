"""Start the app without a window and sign a browser in to it."""

from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
from contextlib import contextmanager
from typing import IO, TYPE_CHECKING, Any
from urllib.parse import urlsplit

import pytest

from tests.e2e.fixtures.workspace import isolated_env

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from playwright.sync_api import Browser

_START_TIMEOUT = 60


def _forward(stream: IO[str], lines: queue.Queue[str | None]) -> None:
    """Keep reading so the app never blocks on a full pipe; ``None`` marks the end."""
    for line in stream:
        lines.put(line)
    lines.put(None)


def _ready_url(lines: queue.Queue[str | None]) -> str | None:
    """The start-up link from the app's ready line, or ``None`` if it never arrives."""
    try:
        while (line := lines.get(timeout=_START_TIMEOUT)) is not None:
            if line.startswith("{") and (message := json.loads(line)).get("event") == "ready":
                return str(message["url"])
    except queue.Empty:
        pass
    return None


@contextmanager
def _run_app(workspace: Path) -> Iterator[str]:
    """Run the app on a data folder and give its start-up link, which works only once."""
    errors = workspace / "server-stderr.log"
    with errors.open("w", encoding="utf-8") as stderr:
        process = subprocess.Popen(
            [sys.executable, "-m", "equicast_desktop", "--no-window"],
            cwd=workspace,
            env=isolated_env(workspace),
            stdout=subprocess.PIPE,
            stderr=stderr,
            text=True,
        )
        try:
            assert process.stdout is not None
            lines: queue.Queue[str | None] = queue.Queue()
            threading.Thread(target=_forward, args=(process.stdout, lines), daemon=True).start()
            url = _ready_url(lines)
            if url is None:
                pytest.fail(f"The app did not start:\n{errors.read_text(encoding='utf-8')}")
            yield url
        finally:
            process.terminate()
            process.wait(timeout=30)


@pytest.fixture(scope="session")
def app_url(workspace: Path) -> Iterator[str]:
    """Run the app for the whole session and give its start-up link."""
    with _run_app(workspace) as url:
        yield url


@pytest.fixture(scope="session")
def base_url(app_url: str) -> str:
    """The app's address, so that specs can use ``page.goto("/")``."""
    parts = urlsplit(app_url)
    return f"{parts.scheme}://{parts.netloc}"


@pytest.fixture(scope="session")
def browser_context_args(
    browser_context_args: dict[str, Any], browser: Browser, app_url: str, base_url: str
) -> dict[str, Any]:
    """Open the start-up link once and give every test the session cookie it returns."""
    context = browser.new_context()
    try:
        context.new_page().goto(app_url)
        state = context.storage_state()
    finally:
        context.close()
    return {**browser_context_args, "base_url": base_url, "storage_state": state}
