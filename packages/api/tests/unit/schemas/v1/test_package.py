import equicast_api._schemas._v1 as v1
from equicast_api._schemas._v1 import _market as market_package


def test_every_exported_name_exists() -> None:
    assert all(hasattr(v1, name) for name in v1.__all__)


def test_the_exports_are_sorted_and_unique() -> None:
    assert v1.__all__ == sorted(v1.__all__)
    assert len(set(v1.__all__)) == len(v1.__all__)


def test_every_exported_name_is_a_model_or_an_event_union() -> None:
    from pydantic import BaseModel

    for name in v1.__all__:
        item = getattr(v1, name)
        assert name == "EventResponse" or (
            isinstance(item, type) and issubclass(item, BaseModel)
        ), name


def test_the_expected_models_are_exported() -> None:
    assert {
        "AccountCreate",
        "AuthStatusResponse",
        "Credentials",
        "HoldingCreate",
        "InstrumentResponse",
        "PieCreate",
        "ScreenerResponse",
        "SettingsOptionsResponse",
        "StatsResponse",
        "UserResponse",
        "WhoAmIResponse",
    } <= set(v1.__all__)


def test_the_instrument_model_lives_in_the_market_package() -> None:
    assert v1.InstrumentResponse is market_package.InstrumentResponse


def test_every_model_is_an_object_in_the_openapi_schema() -> None:
    from pydantic import BaseModel

    for name in v1.__all__:
        item = getattr(v1, name)
        if isinstance(item, type) and issubclass(item, BaseModel):
            assert item.model_json_schema()["type"] == "object", name


def test_importing_the_package_loads_no_model_module() -> None:
    import subprocess
    import sys

    code = (
        "import sys, equicast_api._schemas._v1 as v1; "
        "skip = 'equicast_api._schemas._v1._exports'; "
        "print([m for m in sys.modules "
        "if m.startswith('equicast_api._schemas._v1._') and m != skip])"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "[]"


def test_a_name_is_loaded_from_its_module_on_first_use() -> None:
    from equicast_api._schemas._v1._users._settings import SettingsUpdate

    assert v1.SettingsUpdate is SettingsUpdate
    assert v1.__dict__["SettingsUpdate"] is SettingsUpdate


def test_an_unknown_name_is_an_attribute_error() -> None:
    import pytest

    with pytest.raises(AttributeError, match="no attribute 'Nope'"):
        v1.Nope  # noqa: B018
