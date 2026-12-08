import dataclasses

import pytest

from equicast_screener import _duplicates
from equicast_screener._config import _settings
from equicast_screener._duplicates import _Listed, _secondary_listings, _traded_dollars

RATES = {"USD": 1.0, "EUR": 1.1, "GBp": 1.25, "GBP": 125.0}


def _listed(symbol: str, name: str = "Acme Corp", **values: object) -> _Listed:
    fields: dict[str, object] = {
        "exchange": "NYQ",
        "currency": "USD",
        "price": 10.0,
        "average_volume": 1_000.0,
        "market_cap_usd": 1e9,
    }
    return _Listed(symbol=symbol, name=name, **{**fields, **values})  # type: ignore[arg-type]


def test_the_thresholds_come_from_the_settings() -> None:
    table = _settings()["market_cap"]

    assert table["tolerance"] == _duplicates.CAP_TOLERANCE
    assert table["min_turnover"] == _duplicates.MIN_TURNOVER
    assert vars(_duplicates)["CAP_TOLERANCE"] == table["tolerance"]  # cached once read


def test_unknown_module_attributes_are_rejected() -> None:
    with pytest.raises(AttributeError, match="no attribute 'MISSING'"):
        _duplicates.MISSING  # noqa: B018


def test_a_listing_is_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        _listed("ACME").symbol = "OTHER"  # type: ignore[misc]


def test_traded_dollars_are_price_times_volume_at_the_rate() -> None:
    assert _traded_dollars(_listed("A", currency="EUR"), RATES) == 10.0 * 1_000.0 * 1.1


def test_traded_dollars_allow_for_a_currency_quoted_in_pence() -> None:
    assert _traded_dollars(_listed("A", currency="GBp"), RATES) == 10.0 * 1_000.0 * 1.25 / 100


@pytest.mark.parametrize(
    "item",
    [
        _listed("A", price=None),
        _listed("A", average_volume=None),
        _listed("A", currency="XYZ"),
    ],
)
def test_traded_dollars_are_zero_when_something_is_unknown(item: _Listed) -> None:
    assert _traded_dollars(item, RATES) == 0.0


def test_nothing_is_secondary_without_listings() -> None:
    assert _secondary_listings([], RATES) == set()


def test_a_company_listed_once_has_no_copies() -> None:
    assert _secondary_listings([_listed("ACME")], RATES) == set()


def test_the_listing_that_trades_most_is_main_and_the_others_are_copies() -> None:
    items = [
        _listed("ACME", exchange="NYQ", average_volume=1e6),
        _listed("ACME.MX", exchange="MEX", average_volume=10.0),
        _listed("ACME.DE", exchange="GER", average_volume=500.0),
    ]

    assert _secondary_listings(items, RATES) == {"ACME.MX", "ACME.DE"}


def test_trading_is_compared_in_dollars() -> None:
    items = [
        _listed("ACME", exchange="NYQ", currency="USD", average_volume=1_000.0),
        _listed("ACME.L", exchange="LSE", currency="GBP", average_volume=1_000.0),
    ]

    assert _secondary_listings(items, RATES) == {"ACME"}  # a pound is worth more than a dollar


def test_share_classes_on_one_exchange_are_all_kept() -> None:
    items = [_listed("ACME-A", market_cap_usd=1e9), _listed("ACME-B", market_cap_usd=1.05e9)]

    assert _secondary_listings(items, RATES) == set()


def test_a_class_on_the_same_exchange_as_the_main_one_is_not_a_copy() -> None:
    items = [
        _listed("ACME", exchange="NYQ", average_volume=1e6),
        _listed("ACME-B", exchange="NYQ", average_volume=10.0),
        _listed("ACME.MX", exchange="MEX", average_volume=10.0),
    ]

    assert _secondary_listings(items, RATES) == {"ACME.MX"}


def test_names_match_whatever_the_case_and_punctuation() -> None:
    items = [
        _listed("ACME", name="Acme Corp.", exchange="NYQ", average_volume=1e6),
        _listed("ACME.MX", name="ACME  CORP", exchange="MEX", average_volume=10.0),
    ]

    assert _secondary_listings(items, RATES) == {"ACME.MX"}


def test_different_names_are_different_companies() -> None:
    items = [_listed("ACME", name="Acme"), _listed("OTHER", name="Other", exchange="MEX")]

    assert _secondary_listings(items, RATES) == set()


def test_the_same_name_with_very_different_sizes_is_not_one_company() -> None:
    tolerance = _duplicates.CAP_TOLERANCE
    items = [
        _listed("ACME", exchange="NYQ", market_cap_usd=1e9, average_volume=1e6),
        _listed("ACME.MX", exchange="MEX", market_cap_usd=1e9 * tolerance * 2),
    ]

    assert _secondary_listings(items, RATES) == set()


def test_a_chain_of_close_market_caps_is_one_company() -> None:
    tolerance = _duplicates.CAP_TOLERANCE
    step = 1 + (tolerance - 1) / 2
    items = [
        _listed("A", exchange="NYQ", market_cap_usd=1e9, average_volume=1e6),
        _listed("B", exchange="MEX", market_cap_usd=1e9 * step),
        _listed("C", exchange="GER", market_cap_usd=1e9 * step * step * 1.001),
    ]

    assert _secondary_listings(items, RATES) == {"B", "C"}


def test_a_plain_ticker_wins_a_tie_on_trading() -> None:
    items = [
        _listed("ACME.MX", exchange="MEX", average_volume=None),
        _listed("ACME", exchange="NYQ", average_volume=None),
    ]

    assert _secondary_listings(items, RATES) == {"ACME.MX"}


def test_the_larger_market_cap_then_the_symbol_break_the_rest_of_a_tie() -> None:
    larger = [
        _listed("B.X", exchange="MEX", average_volume=None, market_cap_usd=1e9),
        _listed("A.X", exchange="GER", average_volume=None, market_cap_usd=1.01e9),
    ]
    assert _secondary_listings(larger, RATES) == {"B.X"}

    by_symbol = [
        _listed("A.X", exchange="MEX", average_volume=None),
        _listed("B.X", exchange="GER", average_volume=None),
    ]
    assert _secondary_listings(by_symbol, RATES) == {"A.X"}


def test_the_result_does_not_depend_on_the_order_given() -> None:
    items = [
        _listed("ACME", exchange="NYQ", average_volume=1e6),
        _listed("ACME.MX", exchange="MEX", average_volume=10.0),
    ]

    assert _secondary_listings(reversed(items), RATES) == _secondary_listings(items, RATES)


def test_any_iterable_of_listings_is_accepted() -> None:
    items = (
        _listed(s, exchange=e, average_volume=v)
        for s, e, v in [("ACME", "NYQ", 1e6), ("ACME.MX", "MEX", 10.0)]
    )

    assert _secondary_listings(items, RATES) == {"ACME.MX"}
