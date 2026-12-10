import pytest
from pydantic import ValidationError

from equicast_api import _schemas as schemas
from equicast_api._schemas import HealthResponse, ReadyResponse


def test_the_package_exports_the_health_models() -> None:
    assert schemas.__all__ == ["HealthResponse", "ReadyResponse"]
    assert schemas.HealthResponse is HealthResponse
    assert schemas.ReadyResponse is ReadyResponse


def test_health_defaults_to_ok() -> None:
    assert HealthResponse().model_dump() == {"status": "ok"}


@pytest.mark.parametrize("status", ["ready", "OK", "", "down"])
def test_health_accepts_only_ok(status: str) -> None:
    with pytest.raises(ValidationError):
        HealthResponse(status=status)  # type: ignore[arg-type]


def test_ready_needs_a_version_and_defaults_to_ready() -> None:
    assert ReadyResponse(version="1.2.3").model_dump() == {"status": "ready", "version": "1.2.3"}
    with pytest.raises(ValidationError):
        ReadyResponse()  # type: ignore[call-arg]


def test_ready_accepts_only_ready() -> None:
    with pytest.raises(ValidationError):
        ReadyResponse(status="ok", version="1")  # type: ignore[arg-type]


def test_the_version_is_described_in_the_schema() -> None:
    assert ReadyResponse.model_json_schema()["properties"]["version"]["description"]


def test_the_models_serialize_to_json() -> None:
    assert HealthResponse().model_dump_json() == '{"status":"ok"}'
