import pytest

import equicast.errors
from equicast.errors._market import MarketDataError, RateLimitError


def test_market_data_error_is_an_equicast_error() -> None:
    assert issubclass(MarketDataError, equicast.errors.EquiCastError)


def test_rate_limit_error_is_a_market_data_error() -> None:
    assert issubclass(RateLimitError, MarketDataError)


def test_market_data_error_is_not_a_rate_limit_error() -> None:
    assert not issubclass(MarketDataError, RateLimitError)


def test_errors_are_exported_from_the_package() -> None:
    assert equicast.errors.MarketDataError is MarketDataError
    assert equicast.errors.RateLimitError is RateLimitError
    assert "MarketDataError" in equicast.errors.__all__
    assert "RateLimitError" in equicast.errors.__all__


@pytest.mark.parametrize("error_type", [MarketDataError, RateLimitError])
def test_message_is_kept(error_type: type[MarketDataError]) -> None:
    error = error_type("vendor is down")
    assert str(error) == "vendor is down"
    assert error.args == ("vendor is down",)


@pytest.mark.parametrize("error_type", [MarketDataError, RateLimitError])
def test_can_be_raised_without_a_message(error_type: type[MarketDataError]) -> None:
    with pytest.raises(error_type):
        raise error_type


def test_rate_limit_is_caught_as_a_market_data_error() -> None:
    with pytest.raises(MarketDataError) as caught:
        raise RateLimitError("too many requests")
    assert isinstance(caught.value, RateLimitError)


def test_market_data_error_is_not_caught_as_a_rate_limit() -> None:
    def risky() -> None:
        try:
            raise MarketDataError("down")
        except RateLimitError:  # pragma: no cover
            pytest.fail("a plain MarketDataError must not be caught as a rate limit")

    with pytest.raises(MarketDataError) as caught:
        risky()
    assert not isinstance(caught.value, RateLimitError)


def test_cause_is_preserved_when_chained() -> None:
    cause = ConnectionError("no route")

    def fail() -> None:
        try:
            raise cause
        except ConnectionError as error:
            raise MarketDataError("cannot reach vendor") from error

    with pytest.raises(MarketDataError) as caught:
        fail()
    assert caught.value.__cause__ is cause


def test_errors_have_documentation() -> None:
    assert MarketDataError.__doc__
    assert RateLimitError.__doc__
