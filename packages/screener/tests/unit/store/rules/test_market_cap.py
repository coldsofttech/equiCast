from equicast_screener._duplicates import MIN_TURNOVER
from equicast_screener._store._rules._market_cap import _max_market_cap, _plausible
from equicast_screener._sync._settings import MAX_MARKET_CAP_USD

CAP = 1e12
NEEDED = CAP * MIN_TURNOVER  # the dollars that must change hands daily to back CAP


def test_max_market_cap_comes_from_the_settings() -> None:
    assert _max_market_cap() == MAX_MARKET_CAP_USD


def test_unknown_cap_stays_unknown() -> None:
    assert _plausible(None) is None


def test_cap_up_to_the_limit_is_kept() -> None:
    assert _plausible(MAX_MARKET_CAP_USD) == MAX_MARKET_CAP_USD


def test_cap_above_the_limit_is_dropped() -> None:
    assert _plausible(MAX_MARKET_CAP_USD * 2) is None


def test_cap_is_kept_without_trading_figures() -> None:
    assert _plausible(CAP) == CAP
    assert _plausible(CAP, price=1.0, average_volume=1.0) == CAP  # no rate to convert with
    assert _plausible(CAP, price=1.0, rate=1.0) == CAP  # no volume


def test_cap_far_above_what_trades_is_dropped() -> None:
    assert _plausible(CAP, price=1.0, average_volume=NEEDED / 10, rate=1.0) is None


def test_cap_backed_by_enough_trading_is_kept() -> None:
    assert _plausible(CAP, price=1.0, average_volume=NEEDED * 10, rate=1.0) == CAP


def test_turnover_exactly_at_the_minimum_is_kept() -> None:
    assert _plausible(CAP, price=1.0, average_volume=NEEDED, rate=1.0) == CAP


def test_rate_converts_the_traded_amount_to_dollars() -> None:
    assert _plausible(CAP, price=1.0, average_volume=NEEDED * 10, rate=0.01) is None
    assert _plausible(CAP, price=1.0, average_volume=NEEDED / 10, rate=100.0) == CAP


def test_minor_currency_prices_are_scaled_down() -> None:
    price = NEEDED * 50  # in pence this is half the minimum once divided by 100
    pence = _plausible(CAP, price=price, average_volume=1.0, currency="GBp", rate=1.0)
    pounds = _plausible(CAP, price=price, average_volume=1.0, currency="GBP", rate=1.0)

    assert pence is None
    assert pounds == CAP
