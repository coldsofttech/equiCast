"""Fixtures for the end-to-end tests. Windows only, and left out of a normal test run.

Run from the repository root:

    npm --prefix packages/desktop/src/equicast_desktop/ui ci
    npm --prefix packages/desktop/src/equicast_desktop/ui run build
    uv run playwright install chromium
    uv run pytest packages/desktop/tests/e2e -m e2e --no-cov

Add ``-n auto`` to run files side by side.

Every run writes a plain-English summary to ``test-report/summary.html`` and the full
``pytest-html`` report to ``test-report/e2e.html``. Add ``--headed`` to watch, or
``--tracing retain-on-failure`` to debug a failure.
"""

from tests.e2e.fixtures.expectations import expect_timeout
from tests.e2e.fixtures.server import app_url, base_url, browser_context_args
from tests.e2e.fixtures.signed_in import account_app, search_app, signed_in_app
from tests.e2e.fixtures.workspace import workspace

__all__ = [
    "account_app",
    "app_url",
    "base_url",
    "browser_context_args",
    "expect_timeout",
    "search_app",
    "signed_in_app",
    "workspace",
]
