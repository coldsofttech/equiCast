import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import PieCreate, PieResponse


def test_a_pie_needs_only_a_name() -> None:
    assert PieCreate(name="Tech").model_dump() == {"name": "Tech", "description": "", "icon": None}


def test_the_name_is_required() -> None:
    with pytest.raises(ValidationError):
        PieCreate()  # type: ignore[call-arg]


@pytest.mark.parametrize(("field", "limit"), [("name", 100), ("description", 500), ("icon", 100)])
def test_each_text_is_limited(field: str, limit: int) -> None:
    PieCreate(**{"name": "n", field: "x" * limit})
    with pytest.raises(ValidationError):
        PieCreate(**{"name": "n", field: "x" * (limit + 1)})


def test_a_pie_response() -> None:
    assert PieResponse(id=1, name="Tech").model_dump() == {
        "id": 1,
        "name": "Tech",
        "description": "",
        "icon": None,
    }


def test_a_pie_response_needs_an_id_and_a_name() -> None:
    for data in ({"name": "n"}, {"id": 1}):
        with pytest.raises(ValidationError):
            PieResponse(**data)
