import asyncio
import logging

from equicast_api._shutdown_log import _CancelledRequestFilter, _quiet_cancelled_requests


def _record(message: str, error: BaseException | None) -> logging.LogRecord:
    info = (type(error), error, None) if error else None
    return logging.LogRecord("uvicorn.error", logging.ERROR, __file__, 1, message, (), info)


def test_a_cancelled_request_is_dropped() -> None:
    record = _record("Exception in ASGI application\n", asyncio.CancelledError())
    assert _CancelledRequestFilter().filter(record) is False


def test_other_errors_are_kept() -> None:
    kept = _CancelledRequestFilter()
    assert kept.filter(_record("Exception in ASGI application\n", ValueError("boom"))) is True
    assert kept.filter(_record("Exception in ASGI application\n", None)) is True
    assert kept.filter(_record("something else", asyncio.CancelledError())) is True


def test_the_filter_is_added_once() -> None:
    server_log = logging.getLogger("uvicorn.error")
    _quiet_cancelled_requests()
    _quiet_cancelled_requests()
    found = [item for item in server_log.filters if isinstance(item, _CancelledRequestFilter)]
    assert len(found) == 1
    server_log.removeFilter(found[0])
