"""The log filter for connections the webview resets while closing."""

import logging
import sys

from equicast_desktop._app import _keep_log_record

_CLOSING = "Exception in callback _ProactorBasePipeTransport._call_connection_lost()"


def _record(message: str, error: BaseException) -> logging.LogRecord:
    try:
        raise error
    except BaseException:
        return logging.LogRecord("asyncio", logging.ERROR, "", 0, message, (), sys.exc_info())


def test_reset_while_closing_is_dropped() -> None:
    assert not _keep_log_record(_record(_CLOSING, ConnectionResetError()))


def test_other_errors_are_kept() -> None:
    assert _keep_log_record(_record(_CLOSING, ValueError()))
    assert _keep_log_record(_record("Task exception was never retrieved", ConnectionResetError()))
    assert _keep_log_record(logging.LogRecord("asyncio", logging.ERROR, "", 0, _CLOSING, (), None))
