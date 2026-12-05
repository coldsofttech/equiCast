import dataclasses
from typing import Any

import pytest

import equicast_market.models as models


def test_all_lists_every_public_name() -> None:
    assert sorted(models.__all__) == [
        "CompanyProfile",
        "Dividend",
        "EarningsEvent",
        "FundFacts",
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
