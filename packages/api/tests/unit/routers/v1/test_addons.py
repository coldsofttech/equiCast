from pathlib import Path

import pytest
from equicast import AddonUi
from fastapi.testclient import TestClient

from equicast_api._main import create_app


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> TestClient:
    (tmp_path / "index.js").write_text("export const contract = 1;")
    found = AddonUi("heatmap", tmp_path, "index.js", "", ("settings",))
    monkeypatch.setattr("equicast.addon_ui", lambda: (found,), raising=False)
    monkeypatch.setattr(
        "equicast.addon_ui_file",
        lambda name, path: tmp_path / path if path == "index.js" else None,
        raising=False,
    )
    return TestClient(create_app())


def test_the_screens_are_listed(client: TestClient) -> None:
    response = client.get("/api/v1/addons/ui")

    assert response.json() == {
        "items": [{"name": "heatmap", "script": "index.js", "style": None, "slots": ["settings"]}]
    }


def test_a_script_is_served_as_javascript(client: TestClient) -> None:
    response = client.get("/api/v1/addons/ui/heatmap/index.js")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/javascript")


def test_an_unknown_file_is_not_found(client: TestClient) -> None:
    assert client.get("/api/v1/addons/ui/heatmap/other.js").status_code == 404
