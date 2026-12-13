import logging

import pytest

from equicast.market._logs import _logger


def test_logger_name() -> None:
    assert _logger.name == "equicast.market"


def test_logger_is_the_named_logger() -> None:
    assert logging.getLogger("equicast.market") is _logger


def test_logger_is_a_child_of_the_equicast_logger() -> None:
    assert _logger.parent is not None
    assert logging.getLogger("equicast.market").name.startswith("equicast.")


def test_logger_has_a_null_handler() -> None:
    assert any(isinstance(handler, logging.NullHandler) for handler in _logger.handlers)


def test_importing_the_package_does_not_add_more_handlers() -> None:
    import importlib

    import equicast.market

    before = len(_logger.handlers)
    importlib.reload(equicast.market)
    assert len(_logger.handlers) == before


def test_package_attaches_the_logger() -> None:
    import equicast.market

    assert equicast.market._logs._logger is _logger


def test_logging_without_configuration_does_not_raise() -> None:
    _logger.warning("nothing is configured to listen to this")


def test_records_reach_the_application(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="equicast.market"):
        _logger.warning("hello %s", "world")
    assert [record.getMessage() for record in caplog.records] == ["hello world"]
    assert caplog.records[0].name == "equicast.market"
