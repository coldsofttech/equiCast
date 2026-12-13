from __future__ import annotations

import dataclasses
from datetime import date

import pytest

from equicast import models
from equicast.models import DividendPayment

DAY = date(2026, 3, 2)


def test_required_fields_and_defaults() -> None:
    payment = DividendPayment(DAY, 0.5, "USD")
    assert (payment.date, payment.amount, payment.currency) == (DAY, 0.5, "USD")
    assert (payment.converted, payment.rate) == (None, None)


def test_a_converted_payment() -> None:
    payment = DividendPayment(DAY, 0.5, "USD", 0.4, 0.8)
    assert (payment.converted, payment.rate) == (0.4, 0.8)


def test_the_currency_may_be_unknown() -> None:
    assert DividendPayment(DAY, 0.5, None).currency is None


def test_positional_field_order() -> None:
    assert [f.name for f in dataclasses.fields(DividendPayment)] == [
        "date",
        "amount",
        "currency",
        "converted",
        "rate",
    ]


@pytest.mark.parametrize("args", [(), (DAY,), (DAY, 0.5)])
def test_the_first_three_fields_are_required(args: tuple[object, ...]) -> None:
    with pytest.raises(TypeError):
        DividendPayment(*args)  # type: ignore[arg-type]


def test_it_is_frozen() -> None:
    payment = DividendPayment(DAY, 0.5, "USD")
    with pytest.raises(dataclasses.FrozenInstanceError):
        payment.amount = 1.0  # type: ignore[misc]


def test_equality_and_hash() -> None:
    assert DividendPayment(DAY, 0.5, "USD", 0.4, 0.8) == DividendPayment(DAY, 0.5, "USD", 0.4, 0.8)
    assert hash(DividendPayment(DAY, 0.5, "USD")) == hash(DividendPayment(DAY, 0.5, "USD"))
    assert DividendPayment(DAY, 0.5, "USD") != DividendPayment(DAY, 0.5, "GBP")


def test_it_is_exported_from_the_package() -> None:
    assert models.DividendPayment is DividendPayment
    assert "DividendPayment" in models.__all__
