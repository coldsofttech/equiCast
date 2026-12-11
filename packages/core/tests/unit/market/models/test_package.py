import dataclasses
from datetime import date, datetime
from typing import Any

import pytest

import equicast.market._models as models
from equicast.market._models import (
    CompanyProfile,
    Dividend,
    Instrument,
    InstrumentDetails,
    NewsArticle,
    Officer,
    PriceBar,
    Quote,
)


def test_all_lists_every_public_name() -> None:
    assert sorted(models.__all__) == [
        "AssetAllocation",
        "CompanyProfile",
        "Dividend",
        "EarningsEvent",
        "FundFacts",
        "FundHolding",
        "FundHoldings",
        "Fundamentals",
        "Instrument",
        "InstrumentDetails",
        "IntradayBar",
        "IntradaySeries",
        "MarketEvent",
        "NewsArticle",
        "Officer",
        "PriceBar",
        "Quote",
        "RatingEvent",
        "SectorWeight",
        "Snapshot",
        "SplitEvent",
    ]


@pytest.mark.parametrize("name", models.__all__)
def test_every_name_in_all_is_exported(name: str) -> None:
    assert hasattr(models, name)


@pytest.mark.parametrize("name", [n for n in models.__all__ if n != "MarketEvent"])
def test_models_are_frozen_dataclasses(name: str) -> None:
    cls: Any = getattr(models, name)
    frozen = cls.__dataclass_params__.frozen
    assert dataclasses.is_dataclass(cls)
    assert frozen is True


@pytest.mark.parametrize(
    "instance",
    [
        Officer("a", "b"),
        Dividend(date(2026, 1, 1), 1.0),
        PriceBar(date(2026, 1, 1), 1, 1, 1, 1, 1),
        Quote(1.0),
        Instrument("A"),
        InstrumentDetails("A"),
        NewsArticle("t", "p", "u", datetime(2026, 1, 1)),
        CompanyProfile(),
    ],
)
def test_instances_are_immutable(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")


def test_equal_instances_compare_equal_and_hash_alike() -> None:
    assert Quote(1.0, 2.0, "USD") == Quote(1.0, 2.0, "USD")
    assert hash(Quote(1.0, 2.0, "USD")) == hash(Quote(1.0, 2.0, "USD"))
    assert Quote(1.0) != Quote(2.0)
    assert Officer("a", "b") != Officer("a", "c")
