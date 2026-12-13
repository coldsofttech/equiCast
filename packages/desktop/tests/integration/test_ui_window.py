"""Starts the real Cornea server (no window) against the built frontend. Windows only."""

import sys
from pathlib import Path

import httpx2 as httpx
import pytest

from equicast_api import _embedded, embedded_api
from equicast_desktop._app import _build_shell

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(sys.platform != "win32", reason="Cornea Shell is Windows only"),
]

DIST = Path(__file__).parents[2] / "src" / "equicast_desktop" / "ui" / "dist"


@pytest.mark.skipif(not DIST.is_dir(), reason="build the frontend first: npm ci && npm run build")
def test_page_api_and_native_action_work_through_cornea(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_embedded, "_refresh_in_background", lambda: None)  # no network calls
    with (
        embedded_api() as api,
        _build_shell(api, window=False) as shell,
        httpx.Client(follow_redirects=True) as client,
    ):
        page = client.get(shell.url)
        assert page.status_code == 200
        assert '<div id="root">' in page.text

        whoami = client.get(f"{shell.base_url}/api/v1/whoami")
        assert whoami.status_code == 200

        info = client.post(
            f"{shell.base_url}/api/bridge/app_info",
            json={},
            headers={"Origin": shell.base_url},  # Cornea refuses a POST from any other origin
        )
        assert info.json()["result"]["name"]
