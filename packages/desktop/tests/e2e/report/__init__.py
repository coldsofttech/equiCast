"""Plain-English reports of the end-to-end run."""

from tests.e2e.report.hooks import (
    pytest_configure,
    pytest_html_results_table_header,
    pytest_html_results_table_row,
    pytest_runtest_logreport,
    pytest_runtest_makereport,
    pytest_sessionfinish,
    pytest_terminal_summary,
)

__all__ = [
    "pytest_configure",
    "pytest_html_results_table_header",
    "pytest_html_results_table_row",
    "pytest_runtest_logreport",
    "pytest_runtest_makereport",
    "pytest_sessionfinish",
    "pytest_terminal_summary",
]
