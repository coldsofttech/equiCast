"""Login workflow: first screen layout.

Where things sit on the screen shown before any user exists, so it runs before
any account is created.
"""

from __future__ import annotations

import itertools
from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.first_run import SCREENS
from tests.e2e.flows.layout import at_screen, box

if TYPE_CHECKING:
    from collections.abc import Iterator

    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App

pytestmark = [pytest.mark.e2e, pytest.mark.parametrize("screen", list(SCREENS))]


@pytest.fixture
def page(app: _App, screen: str) -> Iterator[Page]:
    """The workflow's page at one of ``SCREENS``."""
    from playwright.sync_api import expect

    with at_screen(app.page, screen):
        expect(app.page.get_by_role("heading", name="Create your account")).to_be_visible()
        yield app.page


def test_branding_and_form_each_take_a_half(page: Page, screen: str) -> None:
    """Branding is on the left half, and the form is centred in the right half."""
    width, _ = SCREENS[screen]
    brand = page.get_by_role("complementary")
    panel = box(page.get_by_role("main"))
    form = box(page.get_by_role("main").locator("form"))
    logo = box(brand.get_by_text("equiCast").first)
    headline = box(brand.get_by_role("heading", name="Know where you stand"))

    assert box(brand)["width"] == pytest.approx(width / 2, abs=1)
    assert panel["x"] == pytest.approx(width / 2, abs=1)
    assert form["x"] + form["width"] / 2 == pytest.approx(panel["x"] + panel["width"] / 2, abs=1)
    assert logo["y"] + logo["height"] <= headline["y"]


def test_theme_and_settings_buttons_are_top_right(page: Page, screen: str) -> None:
    """Theme and settings buttons are at the top right."""
    width, _ = SCREENS[screen]
    theme = box(page.get_by_role("button", name="Theme: Dark"))
    settings = box(page.get_by_role("button", name="App settings"))

    assert theme["x"] + theme["width"] <= settings["x"]
    assert theme["y"] == pytest.approx(settings["y"], abs=1)
    assert width - (settings["x"] + settings["width"]) <= 24
    assert settings["y"] <= 24


def test_tabs_and_form_fields_are_in_order(page: Page, screen: str) -> None:
    """The tabs and form fields are in order and fit on screen."""
    _, height = SCREENS[screen]
    sign_in = box(page.get_by_role("tab", name="Sign in"))
    create = box(page.get_by_role("tab", name="Create account"))
    stack = [
        box(page.get_by_role("tablist", name="Account")),
        box(page.get_by_role("heading", name="Create your account")),
        box(page.get_by_label("Username")),
        box(page.get_by_label("Password", exact=True)),
        box(page.get_by_role("button", name="Continue")),
    ]

    assert sign_in["x"] + sign_in["width"] <= create["x"] + 1
    for above, below in itertools.pairwise(stack):
        assert above["y"] + above["height"] <= below["y"]
        assert above["x"] == pytest.approx(below["x"], abs=1)
    assert stack[-1]["y"] + stack[-1]["height"] <= height
