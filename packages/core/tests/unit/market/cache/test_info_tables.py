"""Details and profiles: each has its own table and its own time to live."""

from pathlib import Path

import pytest

from equicast.errors import MarketDataError
from equicast.market._cache import CachedProvider
from equicast.market._models import CompanyProfile, InstrumentDetails, Officer

from .fakes import DAY, FakeProvider, later

DETAILS = InstrumentDetails(
    "AAPL", "Apple Inc.", "NMS", "EQUITY", "US0378331005", "US", "https://apple.com"
)
PROFILE = CompanyProfile(
    description="Phones",
    sector="Tech",
    industry="Hardware",
    website="https://apple.com",
    employees=1,
    ceos=(Officer("Tim", "CEO"),),
)


def test_details_are_kept_for_thirty_days(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    vendor.results["details"] = DETAILS
    cached.details("AAPL")
    later(monkeypatch, 29 * DAY)
    assert cached.details("AAPL") == DETAILS
    assert vendor.count("details") == 1
    later(monkeypatch, 31 * DAY)
    cached.details("AAPL")
    assert vendor.count("details") == 2


def test_details_keep_the_domain_of_the_website(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    from sqlalchemy import select

    from equicast.market._db._models import _InstrumentTable

    vendor.results["details"] = DETAILS
    cached.details("aapl")
    with cached._cache._database.session() as session:
        row = session.scalars(select(_InstrumentTable)).one()
    assert (row.symbol, row.domain, row.name) == ("AAPL", "apple.com", "Apple Inc.")


def test_a_profile_comes_back_whole_with_its_officers(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    vendor.results["profile"] = PROFILE
    cached.profile("AAPL")
    assert cached.profile("AAPL") == PROFILE
    assert vendor.count("profile") == 1


def test_a_profile_is_kept_for_a_week(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    vendor.results["profile"] = PROFILE
    cached.profile("AAPL")
    later(monkeypatch, 6 * DAY)
    cached.profile("AAPL")
    assert vendor.count("profile") == 1
    later(monkeypatch, 8 * DAY)
    cached.profile("AAPL")
    assert vendor.count("profile") == 2


def test_an_older_answer_is_used_when_the_vendor_is_down(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    vendor.results["details"] = DETAILS
    cached.details("AAPL")
    later(monkeypatch, 31 * DAY)
    vendor.error = MarketDataError("down")
    assert cached.details("AAPL") == DETAILS


def test_a_down_vendor_with_nothing_kept_is_an_error(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    vendor.error = MarketDataError("down")
    with pytest.raises(MarketDataError):
        cached.profile("AAPL")


def test_what_is_kept_survives_a_restart(vendor: FakeProvider, tmp_path: Path) -> None:
    vendor.results.update(details=DETAILS, profile=PROFILE, icon=b"png")
    first = CachedProvider(vendor, tmp_path / "c")
    first.details("AAPL")
    first.profile("AAPL")
    first.icon("https://apple.com")
    second = CachedProvider(vendor, tmp_path / "c")
    assert second.details("AAPL") == DETAILS
    assert second.profile("AAPL") == PROFILE
    assert second.icon("https://apple.com") == b"png"
    assert [vendor.count(n) for n in ("details", "profile", "icon")] == [1, 1, 1]


def test_clear_empties_all_three_tables(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results.update(details=DETAILS, profile=PROFILE, icon=b"png")
    cached.details("AAPL")
    cached.profile("AAPL")
    cached.icon("https://apple.com")
    cached.clear()
    cached.details("AAPL")
    cached.profile("AAPL")
    cached.icon("https://apple.com")
    assert [vendor.count(n) for n in ("details", "profile", "icon")] == [2, 2, 2]
