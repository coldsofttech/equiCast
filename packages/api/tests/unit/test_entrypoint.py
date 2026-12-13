import runpy
import sys
from typing import Any

import pytest
import uvicorn

from equicast_api import __main__ as entry
from equicast_api import _logs as api_logs
from equicast_api._config import get_settings


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> list[tuple[tuple[object, ...], dict[str, object]]]:
    calls: list[tuple[tuple[object, ...], dict[str, object]]] = []
    monkeypatch.setattr(uvicorn, "run", lambda *args, **kwargs: calls.append((args, kwargs)))
    monkeypatch.setattr(api_logs, "start_logging", lambda: calls.append((("logging",), {})))
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "none")
    get_settings.cache_clear()
    return calls


def test_the_app_is_started_from_its_factory(run: list[Any]) -> None:
    entry.serve()
    args, kwargs = run[-1]
    assert args == ("equicast_api._main:create_app",)
    assert kwargs["factory"] is True


def test_there_is_one_worker_and_no_reload(run: list[Any]) -> None:
    entry.serve()
    kwargs = run[-1][1]
    assert (kwargs["workers"], kwargs["reload"]) == (1, False)


def test_uvicorn_leaves_its_logs_to_the_package_handlers(run: list[Any]) -> None:
    entry.serve()
    assert run[-1][1]["log_config"] is None


def test_logging_is_started_before_the_server(run: list[Any]) -> None:
    entry.serve()
    assert [call[0][0] for call in run] == ["logging", "equicast_api._main:create_app"]


def test_the_host_and_port_come_from_the_settings(
    run: list[Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EQUICAST_API_HOST", "10.0.0.5")
    monkeypatch.setenv("EQUICAST_API_PORT", "9001")
    get_settings.cache_clear()
    entry.serve()
    kwargs = run[-1][1]
    assert (kwargs["host"], kwargs["port"]) == ("10.0.0.5", 9001)


def test_arguments_win_over_the_settings(run: list[Any]) -> None:
    entry.serve(host="0.0.0.0", port=1234)  # noqa: S104
    kwargs = run[-1][1]
    assert (kwargs["host"], kwargs["port"]) == ("0.0.0.0", 1234)  # noqa: S104


def test_port_zero_is_respected(run: list[Any]) -> None:
    entry.serve(port=0)
    assert run[-1][1]["port"] == 0


def test_an_empty_host_falls_back_to_the_settings(run: list[Any]) -> None:
    entry.serve(host="")
    assert run[-1][1]["host"] == "127.0.0.1"


def test_a_misconfigured_authentication_stops_everything_before_logging(
    run: list[Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "api_key")
    monkeypatch.delenv("EQUICAST_API_API_KEYS", raising=False)
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="EQUICAST_API_API_KEYS"):
        entry.serve()
    assert run == []


def test_running_the_module_serves(run: list[Any], monkeypatch: pytest.MonkeyPatch) -> None:
    # Run it afresh, as ``python -m`` does, instead of on top of the copy imported above.
    monkeypatch.delitem(sys.modules, "equicast_api.__main__")
    runpy.run_module("equicast_api.__main__", run_name="__main__")
    assert run[-1][0] == ("equicast_api._main:create_app",)


def test_importing_the_module_does_not_serve(
    run: list[Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delitem(sys.modules, "equicast_api.__main__")
    runpy.run_module("equicast_api.__main__", run_name="not_main")
    assert run == []
