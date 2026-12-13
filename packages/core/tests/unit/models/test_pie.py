from __future__ import annotations

import dataclasses

import pytest

from equicast import models
from equicast.models import Pie


def test_required_fields_and_defaults() -> None:
    pie = Pie(1, 2, "Tech")
    assert (pie.id, pie.account_id, pie.name) == (1, 2, "Tech")
    assert (pie.description, pie.icon) == ("", None)


def test_every_field_can_be_set() -> None:
    pie = Pie(1, 2, "Tech", "Big tech", "rocket")
    assert (pie.description, pie.icon) == ("Big tech", "rocket")


def test_positional_field_order() -> None:
    assert [f.name for f in dataclasses.fields(Pie)] == [
        "id",
        "account_id",
        "name",
        "description",
        "icon",
    ]


@pytest.mark.parametrize("args", [(), (1,), (1, 2)])
def test_the_first_three_fields_are_required(args: tuple[object, ...]) -> None:
    with pytest.raises(TypeError):
        Pie(*args)  # type: ignore[arg-type]


def test_it_is_frozen() -> None:
    pie = Pie(1, 2, "Tech")
    with pytest.raises(dataclasses.FrozenInstanceError):
        pie.name = "Other"  # type: ignore[misc]


def test_equality_and_hash() -> None:
    assert Pie(1, 2, "Tech") == Pie(1, 2, "Tech")
    assert hash(Pie(1, 2, "Tech")) == hash(Pie(1, 2, "Tech"))
    assert Pie(1, 2, "Tech") != Pie(1, 2, "Energy")


def test_it_is_exported_from_the_package() -> None:
    assert models.Pie is Pie
    assert "Pie" in models.__all__
