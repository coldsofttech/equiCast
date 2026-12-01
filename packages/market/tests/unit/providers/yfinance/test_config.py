from equicast_market.providers.yfinance import config


def test_values() -> None:
    assert config.MIN_INTERVAL_SECONDS == 1.0
    assert config.MAX_RETRIES == 3
    assert config.BASE_DELAY_SECONDS == 1.0
    assert config.MAX_DELAY_SECONDS == 15.0


def test_module_only_holds_these_settings() -> None:
    public = {name for name in vars(config) if not name.startswith("_")}
    assert public == {
        "MIN_INTERVAL_SECONDS",
        "MAX_RETRIES",
        "BASE_DELAY_SECONDS",
        "MAX_DELAY_SECONDS",
    }


def test_values_are_sensible() -> None:
    assert config.MIN_INTERVAL_SECONDS > 0
    assert config.MAX_RETRIES >= 0
    assert 0 < config.BASE_DELAY_SECONDS <= config.MAX_DELAY_SECONDS
