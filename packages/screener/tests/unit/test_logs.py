import logging

import pytest

from equicast_screener._logs import _logger


def test_the_logger_is_named_for_the_screener() -> None:
    assert _logger is logging.getLogger("equicast.screener")
    assert _logger.name == "equicast.screener"


def test_it_has_a_null_handler_so_a_library_stays_quiet() -> None:
    assert any(isinstance(handler, logging.NullHandler) for handler in _logger.handlers)


def test_records_reach_a_handler_the_application_adds(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="equicast.screener"):
        _logger.warning("something happened")

    assert "something happened" in caplog.text
