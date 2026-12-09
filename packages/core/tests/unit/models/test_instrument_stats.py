from __future__ import annotations

import dataclasses

import pytest

from equicast import models
from equicast.models import InstrumentStats, PriceRange

FIGURES = [f.name for f in dataclasses.fields(InstrumentStats)]
OPTIONAL = [
    name for name in FIGURES if name not in {"currency", "day", "year", "dividend_frequency"}
]


# --- PriceRange ---------------------------------------------------------------------------------


def test_a_price_range_holds_a_low_and_a_high() -> None:
    price_range = PriceRange(1.0, 2.0)
    assert (price_range.low, price_range.high) == (1.0, 2.0)


def test_a_price_range_needs_both_values() -> None:
    with pytest.raises(TypeError):
        PriceRange(1.0)  # type: ignore[call-arg]


def test_a_price_range_is_frozen_and_comparable() -> None:
    price_range = PriceRange(1.0, 2.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        price_range.low = 0.0  # type: ignore[misc]
    assert price_range == PriceRange(1.0, 2.0)
    assert hash(price_range) == hash(PriceRange(1.0, 2.0))
    assert price_range != PriceRange(1.0, 3.0)


def test_a_price_range_does_not_check_its_order() -> None:
    assert PriceRange(5.0, 1.0).low == 5.0


# --- InstrumentStats ----------------------------------------------------------------------------


def test_everything_has_a_default() -> None:
    assert InstrumentStats().currency == ""


@pytest.mark.parametrize("name", OPTIONAL)
def test_every_figure_defaults_to_missing(name: str) -> None:
    assert getattr(InstrumentStats(), name) is None


@pytest.mark.parametrize("name", ["dividend_frequency", "day", "year"])
def test_the_non_numeric_figures_default_to_missing(name: str) -> None:
    assert getattr(InstrumentStats(), name) is None


def test_the_figure_names() -> None:
    assert FIGURES == [
        "currency",
        "price",
        "market_cap",
        "pe_ratio",
        "beta",
        "volatility",
        "dividend_yield",
        "dividend_rate",
        "dividend_frequency",
        "payout_ratio",
        "forward_pe",
        "peg_ratio",
        "price_to_book",
        "price_to_sales",
        "ev_to_ebitda",
        "trailing_eps",
        "forward_eps",
        "free_cash_flow_per_share",
        "gross_margin",
        "operating_margin",
        "profit_margin",
        "return_on_equity",
        "return_on_assets",
        "debt_to_equity",
        "sharpe_ratio",
        "max_drawdown",
        "day",
        "year",
    ]


def test_figures_can_be_set_by_keyword() -> None:
    stats = InstrumentStats(
        currency="USD",
        price=100.0,
        pe_ratio=25.0,
        dividend_frequency="quarterly",
        day=PriceRange(98.0, 102.0),
        year=PriceRange(80.0, 120.0),
    )
    assert (stats.currency, stats.price, stats.pe_ratio) == ("USD", 100.0, 25.0)
    assert stats.dividend_frequency == "quarterly"
    assert (stats.day, stats.year) == (PriceRange(98.0, 102.0), PriceRange(80.0, 120.0))


def test_the_currency_is_first() -> None:
    assert InstrumentStats("GBP").currency == "GBP"


def test_a_missing_figure_is_not_zero() -> None:
    stats = InstrumentStats(price=0.0)
    assert stats.price == 0.0
    assert stats.market_cap is None


def test_it_is_frozen() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        InstrumentStats().price = 1.0  # type: ignore[misc]


def test_equality_and_hash() -> None:
    first = InstrumentStats(price=1.0, day=PriceRange(1.0, 2.0))
    second = InstrumentStats(price=1.0, day=PriceRange(1.0, 2.0))
    assert first == second
    assert hash(first) == hash(second)
    assert first != InstrumentStats(price=2.0, day=PriceRange(1.0, 2.0))


def test_replace_makes_a_changed_copy() -> None:
    stats = InstrumentStats(price=1.0)
    assert dataclasses.replace(stats, beta=1.2).beta == 1.2
    assert stats.beta is None


def test_they_are_exported_from_the_package() -> None:
    assert models.InstrumentStats is InstrumentStats
    assert models.PriceRange is PriceRange
    assert {"InstrumentStats", "PriceRange"} <= set(models.__all__)
