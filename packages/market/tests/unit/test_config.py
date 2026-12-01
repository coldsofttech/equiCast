import pytest

import equicast_market.config as config
import equicast_market.config.settings as settings


def test_timeout_is_a_positive_number() -> None:
    assert isinstance(config.TIMEOUT_SECONDS, int | float)
    assert not isinstance(config.TIMEOUT_SECONDS, bool)
    assert config.TIMEOUT_SECONDS > 0


def test_timeout_is_five_seconds() -> None:
    assert config.TIMEOUT_SECONDS == 5


def test_every_exported_name_comes_from_the_settings() -> None:
    for name in config.__all__:
        assert getattr(config, name) is getattr(settings, name)


def test_unknown_name_is_an_attribute_error() -> None:
    with pytest.raises(AttributeError, match="no attribute 'MISSING'"):
        config.MISSING  # noqa: B018


def test_icon_settings() -> None:
    assert config.FAVICON_URL.startswith("https://")
    assert "{domain}" in config.FAVICON_URL
    assert config.MAX_ICON_BYTES == 200_000
    assert config.MAX_NEWS_IMAGE_BYTES == 3_000_000


def test_host_settings() -> None:
    assert settings.DEFAULT_HOSTS == ("media.zenfs.com", "s.yimg.com")
    assert (settings.COMPANY_DIR, settings.APP_DIR) == ("ColdSoft Technologies", "equiCast")
    assert (settings.CONFIG_DIR, settings.HOSTS_FILE) == ("config", "news.json")


def test_yahoo_settings() -> None:
    assert config.QUOTE_PATH == "/v7/finance/quote"
    assert config.SUMMARY_PATH == "/v10/finance/quoteSummary/"
    assert config.CHART_PATH == "/v8/finance/chart/"
    assert sorted(config.UNSUPPORTED_TYPES) == ["MONEY_MARKET", "OPTION"]
    assert sorted(config.FUND_TYPES) == ["ETF", "MUTUALFUND"]
    assert config.MUTUAL_FUND == "MUTUALFUND"
    assert config.NEWS_COUNT == 100
    assert config.EARNINGS_LIMIT == 100
    assert config.ISIN_LENGTH == 12
    assert config.INTRADAY_PERIODS == {"1h": "6mo", "5m": "60d"}


def test_yahoo_pacing_and_retries() -> None:
    assert config.MIN_INTERVAL_SECONDS == 1.0
    assert config.MAX_RETRIES == 3
    assert config.BASE_DELAY_SECONDS == 1.0
    assert config.MAX_DELAY_SECONDS == 15.0
    assert config.BULK_RETRIES == 2
    assert config.BULK_RETRY_SECONDS == 1.0
    assert config.HISTORY_DAYS == 400
