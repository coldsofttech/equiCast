import pytest

import equicast.screener
from equicast.screener import _models
from equicast.screener._store import ScreenerStore
from equicast.screener._sync import ScreenerSync


def test_every_public_name_is_listed_and_can_be_imported() -> None:
    for name in equicast.screener.__all__:
        assert getattr(equicast.screener, name) is not None


def test_every_export_is_declared_once() -> None:
    assert sorted(equicast.screener._EXPORTS) == sorted(equicast.screener.__all__)
    assert len(set(equicast.screener.__all__)) == len(equicast.screener.__all__)


@pytest.mark.parametrize("name", ["Listing", "ScreenFilter", "ScreenerPage", "SyncStatus"])
def test_models_come_from_the_models_module(name: str) -> None:
    assert getattr(equicast.screener, name) is getattr(_models, name)


def test_the_store_and_the_sync_come_from_their_packages() -> None:
    assert equicast.screener.ScreenerStore is ScreenerStore
    assert equicast.screener.ScreenerSync is ScreenerSync


def test_a_name_is_cached_on_the_package_once_read() -> None:
    equicast.screener.__dict__.pop("Listing", None)

    value = equicast.screener.Listing

    assert vars(equicast.screener)["Listing"] is value


def test_names_can_be_imported_with_from() -> None:
    namespace: dict[str, object] = {}

    exec("from equicast.screener import ScreenerStore, ScreenFilter", namespace)  # noqa: S102

    assert namespace["ScreenerStore"] is ScreenerStore
    assert namespace["ScreenFilter"] is _models.ScreenFilter


def test_unknown_names_are_rejected() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        equicast.screener.missing  # noqa: B018


def test_importing_the_package_does_not_load_the_heavy_modules() -> None:
    import subprocess
    import sys

    code = (
        "import sys, equicast.screener;"
        "print([m for m in ('sqlalchemy', 'equicast.screener._store', 'equicast.screener._sync')"
        " if m in sys.modules])"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True
    )

    assert result.stdout.strip() == "[]"
