import dataclasses

import pytest

from equicast.screener._models import (
    SyncStatus,
)


def _status(**changes: object) -> SyncStatus:
    values: dict[str, object] = {
        "state": "idle",
        "done": 0,
        "total": 0,
        "last_completed": None,
        "refresh_mode": "daily",
        "ready": 0,
    }
    return SyncStatus(**{**values, **changes})  # type: ignore[arg-type]


def test_sync_status_defaults() -> None:
    status = _status()

    assert status.error == ""
    assert status.rate_limited is False
    assert status.resume_in == 0
    assert status.phase == "prices"
    assert (status.threads, status.max_threads) == (0, 1)


def test_dataclasses_replace_returns_a_changed_copy() -> None:
    status = _status()

    running = dataclasses.replace(status, state="running", done=3)

    assert (running.state, running.done) == ("running", 3)
    assert status.state == "idle"


@pytest.mark.parametrize(
    "instance",
    [_status()],
)
def test_sync_status_is_frozen(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")
