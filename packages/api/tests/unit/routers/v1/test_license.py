"""The license endpoints."""

from __future__ import annotations

import pytest
from equicast import LicenseError, LicenseInfo, LicenseRequest, NoAddonsError
from fastapi.testclient import TestClient

_URL = "/api/v1/license"


def test_status(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("equicast.license_status", lambda: LicenseInfo(False, False))

    response = client.get(_URL)

    assert response.status_code == 200
    assert response.json()["addons_installed"] is False


@pytest.mark.parametrize(("error", "code"), [(NoAddonsError, 409), (LicenseError, 422)])
def test_refused_key(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, error: type[Exception], code: int
) -> None:
    def refuse(key: str) -> LicenseInfo:
        raise error("refused")

    monkeypatch.setattr("equicast.set_license", refuse)

    response = client.put(_URL, json={"key": "abc"})

    assert response.status_code == code
    assert response.json()["detail"] == "refused"


def test_remove(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("equicast.remove_license", lambda: LicenseInfo(True, False))

    assert client.delete(_URL).json()["active"] is False


def test_request(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "equicast.request_license",
        lambda kind: LicenseRequest(kind, "abc123", "a@example.com", "s", "m"),
    )

    response = client.post(f"{_URL}/request", json={"type": "trial"})

    assert response.json()["device_hash"] == "abc123"
