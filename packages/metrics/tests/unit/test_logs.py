import importlib
import logging

import pytest

import equicast_metrics
from equicast_metrics._logs import _logger


def test_logger_name() -> None:
    assert _logger.name == "equicast.metrics"


def test_logger_is_the_named_logger() -> None:
    assert logging.getLogger("equicast.metrics") is _logger


def test_logger_has_a_null_handler() -> None:
    assert any(isinstance(handler, logging.NullHandler) for handler in _logger.handlers)


def test_importing_the_package_does_not_add_more_handlers() -> None:
    before = len(_logger.handlers)

    importlib.reload(equicast_metrics)

    assert len(_logger.handlers) == before


def test_package_attaches_the_logger() -> None:
    assert equicast_metrics._logs._logger is _logger


def test_records_reach_the_application(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="equicast.metrics"):
        _logger.warning("hello %s", "world")

    assert [record.getMessage() for record in caplog.records] == ["hello world"]
