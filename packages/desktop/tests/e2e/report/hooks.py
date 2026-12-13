"""Pytest hooks that write the summary and tidy the ``pytest-html`` report."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.report._describe import _describe

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path
    from typing import Any

# One entry per test, by node id.
_results: dict[str, dict[str, Any]] = {}
_written: list[Path] = []


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Write ``e2e.html`` unless ``--html`` was typed, replacing the package's usual report."""
    if any(str(arg).startswith("--html") for arg in config.invocation_params.args):
        return
    if config.pluginmanager.hasplugin("html"):
        config.option.htmlpath = "test-report/e2e.html"
        config.option.self_contained_html = True


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    report = yield
    if isinstance(item, pytest.Function) and item.get_closest_marker("e2e"):
        area, name = _describe(item)
        report.user_properties += [("area", area), ("name", name)]
    return report


def _why(report: pytest.TestReport) -> str:
    """The first line of what went wrong."""
    crash = getattr(report.longrepr, "reprcrash", None)
    text = crash.message if crash else str(report.longrepr)
    return text.strip().split("\n")[0][:200]


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    words = dict(report.user_properties)
    if "name" not in words:
        return
    result = _results.setdefault(
        report.nodeid,
        {
            "area": str(words["area"]),
            "name": str(words["name"]),
            "outcome": "passed",
            "why": "",
            "seconds": 0.0,
        },
    )
    # Setup, the test itself and teardown.
    result["seconds"] += report.duration
    if report.failed:
        result.update(outcome="failed", why=_why(report))
    elif report.skipped and result["outcome"] != "failed":
        result["outcome"] = "skipped"


def pytest_sessionfinish(session: pytest.Session) -> None:
    from pathlib import Path

    from tests.e2e.report._page import _render

    # A worker has only its own tests; the main process has them all.
    if not _results or hasattr(session.config, "workerinput"):
        return
    html_report = session.config.getoption("htmlpath", default=None)
    folder = Path(html_report).parent if html_report else session.config.rootpath / "test-report"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "summary.html"
    path.write_text(_render(_results.values()), encoding="utf-8")
    _written.append(path)


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    for path in _written:
        terminalreporter.write_line(f"Simple report: {path}")


@pytest.hookimpl(optionalhook=True)
def pytest_html_results_table_header(cells: list[str]) -> None:
    # The plugin's columns are result, test, duration and links.
    cells[:] = [cells[0], "<th>Area</th>", "<th>What was checked</th>", cells[2]]


@pytest.hookimpl(optionalhook=True)
def pytest_html_results_table_row(report: pytest.TestReport, cells: list[str]) -> None:
    from html import escape

    words = dict(report.user_properties)
    area, name = (escape(str(words.get(key, ""))) for key in ("area", "name"))
    what = name or escape(report.nodeid)
    cells[:] = [cells[0], f"<td>{area}</td>", f"<td>{what}</td>", cells[2]]
