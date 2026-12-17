import dataclasses

import pytest

from equicast.market._models import FundFacts


def test_fund_facts_default_to_missing() -> None:
    assert dataclasses.astuple(FundFacts()) == ("", "", None, None, None, None)


def test_fund_facts_is_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        FundFacts().family = "x"  # type: ignore[misc]
