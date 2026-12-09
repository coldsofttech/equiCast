import os
import socket
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager

import httpx2 as httpx
import pytest

API_KEY = "integration-test-key"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@contextmanager
def _run_server(**settings: str) -> Iterator[str]:
    """Run the real API in a subprocess, the way users start it on its own."""
    port = _free_port()
    env = {
        **os.environ,
        # The server keeps its database and caches here, never in the developer's own.
        "LOCALAPPDATA": tempfile.mkdtemp(),
        "EQUICAST_API_PORT": str(port),
        "EQUICAST_API_HOST": "127.0.0.1",
        # The contract test reads the OpenAPI document from the running server.
        "EQUICAST_API_DOCS_ENABLED": "true",
        **settings,
    }
    process = subprocess.Popen([sys.executable, "-m", "equicast_api"], env=env)
    url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if process.poll() is not None:
                pytest.fail("server exited during startup")
            try:
                if httpx.get(f"{url}/health", timeout=1).status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.2)
        else:
            pytest.fail("server did not become ready")
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.fixture(scope="session")
def base_url() -> Iterator[str]:
    """A server with authentication switched off."""
    with _run_server(EQUICAST_API_AUTH_MODE="none") as url:
        yield url


@pytest.fixture(scope="session")
def user_id(base_url: str) -> int:
    """An account on the server, whose id the per-user market routes are served under."""
    response = httpx.post(
        f"{base_url}/api/v1/auth/register",
        json={"username": "integration", "password": "correct horse battery"},
    )
    return int(response.json()["id"])


@pytest.fixture(scope="session")
def api_key() -> str:
    return API_KEY


@pytest.fixture(scope="session")
def secured_url() -> Iterator[str]:
    """A server that requires the API key in ``API_KEY``."""
    with _run_server(
        EQUICAST_API_AUTH_MODE="api_key", EQUICAST_API_API_KEYS=f'["{API_KEY}"]'
    ) as url:
        yield url
