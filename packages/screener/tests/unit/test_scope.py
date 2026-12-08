import sys

import pytest

from equicast_screener._models import ScopeRule
from equicast_screener._scope import _default_scope, _locale_region
from equicast_screener._sync._settings import DEFAULT_SCOPE_LIMIT, FALLBACK_REGION


@pytest.fixture(autouse=True)
def _locale(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.delenv("LANG", raising=False)
    monkeypatch.setattr("locale.getlocale", lambda: (None, None))


def test_the_region_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANG", "en_GB.UTF-8")

    assert _locale_region() == "gb"


def test_the_region_comes_from_a_hyphenated_locale_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LC_ALL", "de-DE")

    assert _locale_region() == "de"


def test_the_region_comes_from_the_python_locale(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("locale.getlocale", lambda: ("fr_FR", "UTF-8"))

    assert _locale_region() == "fr"


def test_a_locale_with_no_country_has_no_region(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANG", "C")

    assert _locale_region() is None


def test_the_default_is_the_largest_of_the_users_region(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANG", "en_GB.UTF-8")

    scope = _default_scope({"us", "gb"})

    assert scope.everything is False
    assert scope.rules == (ScopeRule("region", ("gb",)),)
    assert scope.limit == DEFAULT_SCOPE_LIMIT


def test_an_unknown_locale_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _default_scope().rules == (ScopeRule("region", (FALLBACK_REGION,)),)


def test_a_region_without_securities_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANG", "en_ZZ")

    assert _default_scope({"us"}).rules == (ScopeRule("region", (FALLBACK_REGION,)),)
