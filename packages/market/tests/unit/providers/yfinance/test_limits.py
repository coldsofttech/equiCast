import pytest

from equicast_market.providers.yfinance._limits import _rate_limited


class YFRateLimitError(Exception):
    """Same class name as the one yfinance raises."""


def test_the_vendors_rate_limit_error_is_recognised_by_name() -> None:
    assert _rate_limited(YFRateLimitError("anything")) is True
    assert _rate_limited(YFRateLimitError()) is True


@pytest.mark.parametrize(
    "message",
    [
        "429",
        "HTTP Error 429: Too Many Requests",
        "Client error 429 for url",
        "too many requests",
        "TOO MANY REQUESTS",
        "Yahoo says: Too Many Requests. Rate limited. Try after a while.",
    ],
)
def test_a_rate_limit_message_is_recognised(message: str) -> None:
    assert _rate_limited(Exception(message)) is True


@pytest.mark.parametrize(
    "message", ["", "404 not found", "connection reset", "timed out", "500 server error"]
)
def test_other_errors_are_not_rate_limits(message: str) -> None:
    assert _rate_limited(Exception(message)) is False


@pytest.mark.parametrize("error", [OSError("reset"), TimeoutError("slow"), ValueError("bad")])
def test_other_exception_types_are_not_rate_limits(error: Exception) -> None:
    assert _rate_limited(error) is False


def test_a_rate_limit_status_in_any_exception_type_counts() -> None:
    assert _rate_limited(OSError("server said 429")) is True


def test_a_similarly_named_class_is_not_enough() -> None:
    class RateLimitError(Exception):
        pass

    assert _rate_limited(RateLimitError("nope")) is False


def test_the_result_is_a_bool() -> None:
    assert type(_rate_limited(Exception("x"))) is bool
    assert type(_rate_limited(Exception("429"))) is bool
