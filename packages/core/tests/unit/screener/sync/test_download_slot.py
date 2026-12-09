import threading

import pytest

from equicast.screener._sync import _settings
from equicast.screener._sync._download_slot import _DOWNLOAD_SLOT, _DownloadSlot


@pytest.fixture(autouse=True)
def quick_poll(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_settings, "DOWNLOAD_POLL_SECONDS", 0.01)


def test_a_free_slot_is_taken_and_can_be_taken_again_once_released() -> None:
    slot = _DownloadSlot()

    assert slot.acquire(threading.Event()) is True
    slot.release()
    assert slot.acquire(threading.Event()) is True


def test_waiting_for_a_taken_slot_ends_when_told_to_stop() -> None:
    slot = _DownloadSlot()
    slot.acquire(threading.Event())
    stop = threading.Event()
    stop.set()

    assert slot.acquire(stop) is False


def test_a_waiting_refresh_gets_the_slot_when_it_is_released() -> None:
    slot = _DownloadSlot()
    slot.acquire(threading.Event())
    timer = threading.Timer(0.05, slot.release)
    timer.start()

    assert slot.acquire(threading.Event()) is True
    timer.join()


def test_every_refresh_shares_one_slot() -> None:
    assert isinstance(_DOWNLOAD_SLOT, _DownloadSlot)
