"""Checking what the browser refuses."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Locator


def is_invalid(field: Locator) -> bool:
    """Whether the browser refuses what the field holds."""
    return bool(field.evaluate("field => !field.validity.valid"))
