import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import WhoAmIResponse


def test_the_caller_has_a_subject_and_a_method() -> None:
    assert WhoAmIResponse(subject="ada", method="api_key").model_dump() == {
        "subject": "ada",
        "method": "api_key",
    }


@pytest.mark.parametrize("data", [{}, {"subject": "ada"}, {"method": "api_key"}])
def test_both_fields_are_required(data: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        WhoAmIResponse(**data)


def test_the_fields_are_described() -> None:
    properties = WhoAmIResponse.model_json_schema()["properties"]
    assert all(p["description"] for p in properties.values())
