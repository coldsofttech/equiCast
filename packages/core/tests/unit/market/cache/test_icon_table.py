"""Icons: one per domain, found ones kept long, missing ones asked about again after a day."""

from pathlib import Path

import pytest

from equicast.errors import MarketDataError
from equicast.market._cache import CachedProvider
from equicast.market._settings import CacheTtls

from .fakes import DAY, FakeProvider, later


@pytest.mark.parametrize(
    "other", ["https://www.apple.com", "https://www.apple.com/about", "https://WWW.Apple.com"]
)
def test_websites_on_one_domain_share_an_icon(
    cached: CachedProvider, vendor: FakeProvider, other: str
) -> None:
    vendor.results["icon"] = b"png"
    cached.icon("https://www.apple.com/investors")
    assert cached.icon(other) == b"png"
    assert vendor.count("icon") == 1


def test_another_domain_has_its_own_icon(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["icon"] = b"png"
    cached.icon("https://apple.com")
    cached.icon("https://microsoft.com")
    assert vendor.count("icon") == 2


@pytest.mark.parametrize("website", ["", "localhost", "https://127.0.0.1", "not a site"])
def test_a_website_without_a_domain_has_no_icon_and_no_request(
    cached: CachedProvider, vendor: FakeProvider, website: str
) -> None:
    assert cached.icon(website) is None
    assert vendor.count("icon") == 0


def test_a_found_icon_is_kept_for_thirty_days(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    vendor.results["icon"] = b"png"
    cached.icon("https://apple.com")
    later(monkeypatch, 29 * DAY)
    cached.icon("https://apple.com")
    assert vendor.count("icon") == 1
    later(monkeypatch, 31 * DAY)
    cached.icon("https://apple.com")
    assert vendor.count("icon") == 2


def test_a_domain_with_no_icon_is_asked_about_again_after_a_day(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert cached.icon("https://apple.com") is None
    assert cached.icon("https://apple.com") is None
    assert vendor.count("icon") == 1
    later(monkeypatch, DAY + 1)
    vendor.results["icon"] = b"png"
    assert cached.icon("https://apple.com") == b"png"
    assert vendor.count("icon") == 2


def test_an_older_icon_is_used_when_a_refresh_fails_and_not_asked_for_again_for_a_day(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    vendor.results["icon"] = b"png"
    cached.icon("https://apple.com")
    later(monkeypatch, 31 * DAY)
    vendor.error = MarketDataError("down")
    assert cached.icon("https://apple.com") == b"png"
    assert cached.icon("https://apple.com") == b"png"
    assert vendor.count("icon") == 2  # the first, and the one refresh that failed
    later(monkeypatch, 32 * DAY + 1)
    vendor.error = None
    vendor.results["icon"] = b"new"
    assert cached.icon("https://apple.com") == b"new"


def test_a_down_vendor_with_no_icon_kept_is_an_error(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    vendor.error = MarketDataError("down")
    with pytest.raises(MarketDataError):
        cached.icon("https://apple.com")


def test_the_times_come_from_the_settings(
    vendor: FakeProvider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    provider = CachedProvider(vendor, tmp_path / "c", CacheTtls(icon=10, icon_missing=2))
    assert provider.icon("https://apple.com") is None
    later(monkeypatch, 3)
    vendor.results["icon"] = b"png"
    assert provider.icon("https://apple.com") == b"png"
    later(monkeypatch, 8)
    provider.icon("https://apple.com")
    assert vendor.count("icon") == 2
