import pytest

import equicast_market.config as config
import equicast_market.config._settings as settings


def test_timeout_is_a_positive_number() -> None:
    assert isinstance(settings._TIMEOUT_SECONDS, int | float)
    assert not isinstance(settings._TIMEOUT_SECONDS, bool)
    assert settings._TIMEOUT_SECONDS > 0


def test_timeout_is_five_seconds() -> None:
    assert settings._TIMEOUT_SECONDS == 5


def test_every_exported_name_comes_from_the_settings() -> None:
    for name in config.__all__:
        assert getattr(config, name) is getattr(settings, name)


def test_unknown_name_is_an_attribute_error() -> None:
    with pytest.raises(AttributeError, match="no attribute 'MISSING'"):
        config.MISSING  # noqa: B018


def test_icon_settings() -> None:
    assert settings._FAVICON_URL.startswith("https://")
    assert "{domain}" in settings._FAVICON_URL
    assert settings._MAX_ICON_BYTES == 200_000
    assert settings._MAX_NEWS_IMAGE_BYTES == 3_000_000


def test_host_settings() -> None:
    assert settings._DEFAULT_HOSTS == ("media.zenfs.com", "s.yimg.com")
    assert (settings._COMPANY_DIR, settings._APP_DIR) == ("ColdSoft Technologies", "equiCast")
    assert (settings._CONFIG_DIR, settings._HOSTS_FILE) == ("config", "news.json")


def test_yahoo_settings() -> None:
    assert settings._QUOTE_PATH == "/v7/finance/quote"
    assert settings._SUMMARY_PATH == "/v10/finance/quoteSummary/"
    assert settings._CHART_PATH == "/v8/finance/chart/"
    assert sorted(settings._UNSUPPORTED_TYPES) == ["MONEY_MARKET", "OPTION"]
    assert sorted(settings._FUND_TYPES) == ["ETF", "MUTUALFUND"]
    assert settings._MUTUAL_FUND == "MUTUALFUND"
    assert settings._NEWS_COUNT == 100
    assert settings._EARNINGS_LIMIT == 100
    assert settings._ISIN_LENGTH == 12
    assert settings._INTRADAY_PERIODS == {"1h": "6mo", "5m": "60d"}


def test_yahoo_pacing_and_retries() -> None:
    assert settings._MIN_INTERVAL_SECONDS == 1.0
    assert settings._MAX_RETRIES == 3
    assert settings._BASE_DELAY_SECONDS == 1.0
    assert settings._MAX_DELAY_SECONDS == 15.0
    assert settings._BULK_RETRIES == 2
    assert settings._BULK_RETRY_SECONDS == 1.0
    assert settings._HISTORY_DAYS == 400
