from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from equicast_addon_api import Licensing, client_licensing, host_licensing


class _Source:
    def __init__(self, path: Path) -> None:
        self.settings_path = path
        self.enabled = True
        self.now: datetime | None = None

    def revoked_license_ids(self) -> frozenset[str]:
        return frozenset({"revoked-1"})

    def features_enabled(self) -> bool:
        return self.enabled

    def trusted_now(self) -> datetime | None:
        return self.now


class _BrokenSource(_Source):
    def features_enabled(self) -> bool:
        raise RuntimeError("source failed")


@pytest.mark.parametrize("adapter", [host_licensing, client_licensing])
def test_adapter_answers_from_the_source(adapter, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    source = _Source(tmp_path / "licensing.json")
    source.enabled = False
    source.now = datetime(2026, 1, 1, tzinfo=UTC)

    licensing: Licensing = adapter(source, "diversification")

    assert licensing.revoked_license_ids() == {"revoked-1"}
    assert licensing.enabled() is False
    assert licensing.trusted_now() == source.now


def test_add_ons_share_one_store(tmp_path: Path) -> None:
    source = _Source(tmp_path / "licensing.json")
    client_licensing(source, "bundle").settings().set("license", "token")

    assert host_licensing(source, "diversification").settings().get("license") == "token"


def test_no_host_is_free_and_read_only() -> None:
    licensing = host_licensing(None, "diversification")
    settings = licensing.settings()
    settings.set("license", "token")
    settings.reset("license")

    assert settings.get("license") is None
    assert settings.get("license", "none") == "none"
    assert licensing.revoked_license_ids() == frozenset()
    assert licensing.enabled() is True
    assert licensing.trusted_now() is None


def test_source_errors_pass_through(tmp_path: Path) -> None:
    licensing = host_licensing(_BrokenSource(tmp_path / "licensing.json"), "diversification")

    with pytest.raises(RuntimeError, match="source failed"):
        licensing.enabled()
