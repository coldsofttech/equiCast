"""A signed-in page, freshly opened on Profile."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.profile import revisit_profile

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App


@pytest.fixture
def page(signed_in_app: _App) -> Page:
    revisit_profile(signed_in_app.page)
    return signed_in_app.page
