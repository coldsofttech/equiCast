import pytest

import equicast_screener
from equicast_screener import _errors, _models
from equicast_screener._store import ScreenerStore
from equicast_screener._sync import ScreenerSync


def test_the_version_is_set() -> None:
    assert equicast_screener.__version__ == "0.1.0"


def test_every_public_name_is_listed_and_can_be_imported() -> None:
    for name in equicast_screener.__all__:
        assert getattr(equicast_screener, name) is not None


def test_every_export_is_declared_once() -> None:
    assert sorted(equicast_screener._EXPORTS) == sorted(equicast_screener.__all__)
    assert len(set(equicast_screener.__all__)) == len(equicast_screener.__all__)


@pytest.mark.parametrize("name", ["ScreenerError", "InvalidPageError", "ScreenerDatabaseError"])
def test_errors_come_from_the_errors_module(name: str) -> None:
    assert getattr(equicast_screener, name) is getattr(_errors, name)


@pytest.mark.parametrize("name", ["Listing", "ScreenFilter", "ScreenerPage", "SyncStatus"])
def test_models_come_from_the_models_module(name: str) -> None:
    assert getattr(equicast_screener, name) is getattr(_models, name)


def test_the_store_and_the_sync_come_from_their_packages() -> None:
    assert equicast_screener.ScreenerStore is ScreenerStore
    assert equicast_screener.ScreenerSync is ScreenerSync


def test_a_name_is_cached_on_the_package_once_read() -> None:
    equicast_screener.__dict__.pop("Listing", None)

    value = equicast_screener.Listing

    assert vars(equicast_screener)["Listing"] is value


def test_names_can_be_imported_with_from() -> None:
    namespace: dict[str, object] = {}

    exec("from equicast_screener import ScreenerStore, ScreenFilter", namespace)  # noqa: S102

    assert namespace["ScreenerStore"] is ScreenerStore
    assert namespace["ScreenFilter"] is _models.ScreenFilter


def test_unknown_names_are_rejected() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        equicast_screener.missing  # noqa: B018


def test_importing_the_package_does_not_load_the_heavy_modules() -> None:
    import subprocess
    import sys

    code = (
        "import sys, equicast_screener;"
        "print([m for m in ('sqlalchemy', 'equicast_screener._store', 'equicast_screener._sync')"
        " if m in sys.modules])"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True
    )

    assert result.stdout.strip() == "[]"
