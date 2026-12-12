from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from equicast_addon_api import AddonError, JsonSettings


def test_concurrent_writers_keep_every_change(tmp_path: Path) -> None:
    path = tmp_path / "licensing.json"
    keys = [f"key-{number}" for number in range(20)]

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda key: JsonSettings(path).set(key, key), keys))

    assert [JsonSettings(path).get(key) for key in keys] == keys


def test_a_held_lock_times_out_without_leaking_the_value(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast_addon_api._settings import _lock

    path = tmp_path / "licensing.json"
    monkeypatch.setattr(_lock, "_TIMEOUT_SECONDS", 0.05)

    with _lock._locked(path), pytest.raises(AddonError) as raised:
        JsonSettings(path).set("license", "secret-token")

    assert "secret-token" not in str(raised.value)
