"""The search passes the ex-dividend date through from its provider."""

from unittest.mock import Mock

from equicast.market import MarketSearch


def test_the_ex_dividend_date_comes_from_the_provider() -> None:
    provider = Mock()
    provider.ex_dividend.return_value = "2026-12-20"

    assert MarketSearch(provider).ex_dividend("msft") == "2026-12-20"
    provider.ex_dividend.assert_called_once()
