"""Sets up end-to-end runs in the process that starts them, including under ``-n``.

Under ``-n``, pytest's main process collects nothing, so it never reads ``e2e/conftest.py``. Without
this, each worker would write the report over the others'.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from typing import Any


# Each worker runs an app and a browser, and all of them ask Yahoo for data.
_MAX_WORKERS = 4


def _is_e2e(config: pytest.Config) -> bool:
    expression = config.option.markexpr
    return "e2e" in expression and "not e2e" not in expression


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_auto_num_workers(config: pytest.Config) -> int | None:
    """Limit ``-n auto`` for end-to-end runs; ``-n <number>`` is still obeyed."""
    return _MAX_WORKERS if _is_e2e(config) else None


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Add the report, for end-to-end runs only."""
    if not _is_e2e(config):
        return
    from tests.e2e import report

    config.pluginmanager.register(report, "equicast-e2e-report")


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_make_scheduler(config: pytest.Config, log: Any) -> Any:
    """Give each file's tests to one worker, and the login files to the same one."""
    if not _is_e2e(config):
        return None
    from tests.e2e.schedule import make_scheduler

    return make_scheduler(config, log)
