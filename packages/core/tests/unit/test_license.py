"""Licensing of add-ons, with fake add-ons in place of the Pro ones."""

from __future__ import annotations

import hashlib
from types import SimpleNamespace
from typing import Any

import pytest

import equicast
from equicast._addons import _loader as _addons
from equicast._license import _device
from equicast._license._host import _Host


class _FakeLicense:
    def __init__(self) -> None:
        self.stored: str | None = None
        self.kit = SimpleNamespace(spec=SimpleNamespace(label="Diversification"))

    def token(self) -> str | None:
        return self.stored

    def install(self, token: str) -> None:
        if token != "good":
            raise ValueError("That license doesn't unlock Diversification.")
        self.stored = token

    def remove(self) -> None:
        self.stored = None

    def allowed(self) -> bool:
        return self.stored is not None

    def check(self) -> Any:
        return SimpleNamespace(
            kind="trial",
            status=SimpleNamespace(value="ok"),
            detail="",
            valid_until=None,
        )


@pytest.fixture
def addon(monkeypatch: pytest.MonkeyPatch) -> _FakeLicense:
    license = _FakeLicense()
    found = {"diversification": SimpleNamespace(license=license)}
    monkeypatch.setattr(_addons, "_load_addons", lambda: found)
    return license


def test_without_addons(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_addons, "_load_addons", dict)

    assert equicast.license_status().addons_installed is False
    with pytest.raises(equicast.NoAddonsError):
        equicast.set_license("good")
    with pytest.raises(equicast.NoAddonsError):
        equicast.remove_license()


def test_request_without_addons(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_addons, "_load_addons", dict)
    monkeypatch.setattr(_device, "_machine_id", lambda: "machine")

    request = equicast.request_license("pro")

    assert request.device_hash == hashlib.sha256(b"equicast-device-v1:machine").hexdigest()
    assert request.device_hash in request.message


def test_set_and_remove(addon: _FakeLicense) -> None:
    info = equicast.set_license("good")

    assert (info.active, info.type, info.status) == (True, "trial", "ok")
    assert info.features[0].unlocked
    assert equicast.remove_license().active is False


def test_refused_license(addon: _FakeLicense) -> None:
    with pytest.raises(equicast.LicenseError, match="doesn't unlock"):
        equicast.set_license("bad")
    assert addon.stored is None


def test_unknown_type_is_refused(addon: _FakeLicense) -> None:
    with pytest.raises(equicast.ValidationError):
        equicast.request_license("gold")


def test_host_always_gives_a_time() -> None:
    # Without one, the licensing runtime refuses every license.
    moment = _Host().trusted_now()

    assert moment.tzinfo is not None
