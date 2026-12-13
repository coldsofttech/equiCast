from typing import Any

import pytest
from fastapi.testclient import TestClient

_PATH = "/api/v1/users/me/market/heatmap-insights"
_FIGURES = {
    "fund": False,
    "sector": "Energy",
    "industry": "Oil",
    "risk_level": 4,
    "day": 1.0,
    "month": None,
    "year": None,
}


def _answer(monkeypatch: pytest.MonkeyPatch, found: Any) -> None:
    monkeypatch.setattr("equicast.heatmap_insights", lambda *_: found, raising=False)


def test_the_figures_are_returned(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _answer(monkeypatch, {"AAA": _FIGURES})

    response = client.post(_PATH, json={"symbols": ["AAA"]})

    assert response.json() == {"items": {"AAA": _FIGURES}}


def test_without_the_addon_it_is_refused(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _answer(monkeypatch, None)

    assert client.post(_PATH, json={"symbols": ["AAA"]}).status_code == 403


def test_symbols_are_required(client: TestClient) -> None:
    assert client.post(_PATH, json={"symbols": []}).status_code == 422
