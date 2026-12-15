from __future__ import annotations

import dataclasses

import pytest

from equicast import models
from equicast.models import Holding


def test_required_fields_and_defaults() -> None:
    holding = Holding(1, 2, "AAPL")
    assert (holding.id, holding.account_id, holding.ticker) == (1, 2, "AAPL")
    assert (holding.name, holding.exchange, holding.instrument_type, holding.website) == ("",) * 4
    assert (holding.quantity, holding.average_price) == (0.0, 0.0)


def test_every_field_can_be_set() -> None:
    holding = Holding(1, 2, "VWRL", "Vanguard", "LSE", "ETF", "https://v.example", 3.5, 99.0)
    assert (holding.name, holding.exchange, holding.instrument_type) == ("Vanguard", "LSE", "ETF")
    assert (holding.website, holding.quantity, holding.average_price) == (
        "https://v.example",
        3.5,
        99.0,
    )


def test_positional_field_order() -> None:
    assert [f.name for f in dataclasses.fields(Holding)] == [
        "id",
        "account_id",
        "ticker",
        "name",
        "exchange",
        "instrument_type",
        "website",
        "quantity",
        "average_price",
        "currency",
        "delisted",
        "delisted_checked",
    ]


@pytest.mark.parametrize("args", [(), (1,), (1, 2)])
def test_the_first_three_fields_are_required(args: tuple[object, ...]) -> None:
    with pytest.raises(TypeError):
        Holding(*args)  # type: ignore[arg-type]


def test_the_numbers_default_to_floats() -> None:
    holding = Holding(1, 2, "AAPL")
    assert type(holding.quantity) is float
    assert type(holding.average_price) is float


def test_it_is_frozen() -> None:
    holding = Holding(1, 2, "AAPL")
    with pytest.raises(dataclasses.FrozenInstanceError):
        holding.quantity = 5.0  # type: ignore[misc]


def test_equality_and_hash() -> None:
    assert Holding(1, 2, "AAPL", quantity=1.0) == Holding(1, 2, "AAPL", quantity=1.0)
    assert hash(Holding(1, 2, "AAPL")) == hash(Holding(1, 2, "AAPL"))
    assert Holding(1, 2, "AAPL") != Holding(1, 2, "MSFT")


def test_replace_makes_a_changed_copy() -> None:
    holding = Holding(1, 2, "AAPL")
    assert dataclasses.replace(holding, quantity=2.0).quantity == 2.0
    assert holding.quantity == 0.0


def test_it_is_exported_from_the_package() -> None:
    assert models.Holding is Holding
    assert "Holding" in models.__all__
