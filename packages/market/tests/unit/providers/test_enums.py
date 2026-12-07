from enum import StrEnum

import pytest

from equicast_market.providers import Provider
from equicast_market.providers._enums import Provider as DirectProvider


def test_provider_is_a_string_enum() -> None:
    assert issubclass(Provider, StrEnum)


def test_provider_is_exported_from_the_package() -> None:
    assert Provider is DirectProvider


def test_yahoo_finance_value() -> None:
    assert Provider.YAHOO_FINANCE == "yahoo_finance"  # type: ignore[comparison-overlap]
    assert Provider.YAHOO_FINANCE.value == "yahoo_finance"


def test_str_is_the_value() -> None:
    assert str(Provider.YAHOO_FINANCE) == "yahoo_finance"
    assert f"{Provider.YAHOO_FINANCE}" == "yahoo_finance"


def test_lookup_by_value() -> None:
    assert Provider("yahoo_finance") is Provider.YAHOO_FINANCE


@pytest.mark.parametrize("value", ["", "Yahoo_Finance", "yahoo", "unknown", None, 1])
def test_unknown_value_is_refused(value: object) -> None:
    with pytest.raises(ValueError, match="is not a valid Provider"):
        Provider(value)  # type: ignore[arg-type]


def test_lookup_by_name() -> None:
    assert Provider["YAHOO_FINANCE"] is Provider.YAHOO_FINANCE


def test_members_are_exactly_the_known_providers() -> None:
    assert [member.name for member in Provider] == ["YAHOO_FINANCE"]
    assert [member.value for member in Provider] == ["yahoo_finance"]


def test_members_are_hashable_and_usable_as_keys() -> None:
    assert {Provider.YAHOO_FINANCE: 1}["yahoo_finance"] == 1  # type: ignore[index]


def test_member_has_documentation() -> None:
    assert Provider.__doc__
