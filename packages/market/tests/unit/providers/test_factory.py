import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from equicast_market.cache import CachedProvider
from equicast_market.config._settings import CacheTtls
from equicast_market.providers import create_provider
from equicast_market.providers._enums import Provider
from equicast_market.providers._factory import create_provider as direct_create_provider

YAHOO_MODULE = "equicast_market.providers.yfinance"


class FakeYahooProvider:
    """Stands in for the real one, which needs the optional ``yfinance`` extra."""

    created = 0

    def __init__(self) -> None:
        type(self).created += 1


@pytest.fixture(autouse=True)
def _fake_yahoo(monkeypatch: pytest.MonkeyPatch) -> None:
    module = types.ModuleType(YAHOO_MODULE)
    module._YahooProvider = FakeYahooProvider  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, YAHOO_MODULE, module)
    FakeYahooProvider.created = 0


@pytest.fixture(autouse=True)
def _close_caches(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Close every cache a test opens, so no sqlite connection is left to the garbage collector."""
    opened: list[CachedProvider] = []
    original = CachedProvider.__init__

    def recording_init(self: CachedProvider, *args: Any, **kwargs: Any) -> None:
        original(self, *args, **kwargs)
        opened.append(self)

    monkeypatch.setattr(CachedProvider, "__init__", recording_init)
    yield
    for provider in opened:
        provider._cache._close()


@pytest.fixture
def made(tmp_path: Path) -> CachedProvider:
    provider = create_provider(Provider.YAHOO_FINANCE, tmp_path / "cache")
    assert isinstance(provider, CachedProvider)
    return provider


def test_create_provider_is_exported_from_the_package() -> None:
    assert create_provider is direct_create_provider


def test_yahoo_finance_is_wrapped_in_a_cache(made: CachedProvider) -> None:
    assert isinstance(made._provider, FakeYahooProvider)


def test_one_vendor_is_created_per_call(tmp_path: Path) -> None:
    create_provider(Provider.YAHOO_FINANCE, tmp_path / "a")
    create_provider(Provider.YAHOO_FINANCE, tmp_path / "b")
    assert FakeYahooProvider.created == 2


def test_default_ttls_are_used_when_none_is_given(made: CachedProvider) -> None:
    assert made._ttls == CacheTtls()


def test_explicit_ttls_are_passed_on(tmp_path: Path) -> None:
    ttls = CacheTtls(news=5, search=7)
    provider = create_provider(Provider.YAHOO_FINANCE, tmp_path / "c", ttls)
    assert isinstance(provider, CachedProvider)
    assert provider._ttls is ttls


def test_ttls_may_be_passed_by_keyword(tmp_path: Path) -> None:
    ttls = CacheTtls(icon=9)
    provider = create_provider(Provider.YAHOO_FINANCE, tmp_path / "c", ttls=ttls)
    assert isinstance(provider, CachedProvider)
    assert provider._ttls.icon == 9


def test_the_cache_lives_in_the_given_directory(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "cache"
    create_provider(Provider.YAHOO_FINANCE, target)
    assert target.is_dir()


def test_the_provider_may_be_given_as_its_string_value(tmp_path: Path) -> None:
    # A StrEnum member is its value, so the setting's text selects the same provider.
    provider = create_provider(Provider("yahoo_finance"), tmp_path / "c")
    assert isinstance(provider, CachedProvider)


def test_a_missing_extra_raises_import_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setitem(sys.modules, YAHOO_MODULE, None)
    with pytest.raises(ImportError):
        create_provider(Provider.YAHOO_FINANCE, tmp_path / "c")


def test_a_missing_extra_creates_no_cache_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setitem(sys.modules, YAHOO_MODULE, None)
    target = tmp_path / "c"
    with pytest.raises(ImportError):
        create_provider(Provider.YAHOO_FINANCE, target)
    assert not target.exists()


def test_the_vendor_is_only_imported_when_needed() -> None:
    import equicast_market.providers._factory as factory

    source = Path(factory.__file__).read_text(encoding="utf-8")
    top_level = [line for line in source.splitlines() if line.startswith(("import", "from"))]
    assert not any("yfinance" in line for line in top_level)


def test_an_unsupported_provider_is_refused(tmp_path: Path) -> None:
    class Other:
        def __str__(self) -> str:
            return "other"

    unsupported: Any = Other()
    with pytest.raises(ValueError, match="unsupported provider: other"):
        create_provider(unsupported, tmp_path / "c")
