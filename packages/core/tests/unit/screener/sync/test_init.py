import pytest

from equicast.screener import _sync
from equicast.screener._sync import _settings
from equicast.screener._sync._sync import ScreenerSync


def test_exports() -> None:
    assert _sync.__all__ == [
        "BATCH_SIZE",
        "MAX_MARKET_CAP_USD",
        "MAX_OFFSET",
        "MAX_PAGE_SIZE",
        "REFRESH_MODES",
        "ScreenerSync",
    ]


def test_screener_sync_is_loaded_on_first_access() -> None:
    assert _sync.ScreenerSync is ScreenerSync


@pytest.mark.parametrize(
    "name", ["BATCH_SIZE", "MAX_MARKET_CAP_USD", "MAX_OFFSET", "MAX_PAGE_SIZE", "REFRESH_MODES"]
)
def test_settings_are_re_exported(name: str) -> None:
    assert getattr(_sync, name) == getattr(_settings, name)


def test_unknown_attributes_are_rejected() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        _sync.missing  # noqa: B018
