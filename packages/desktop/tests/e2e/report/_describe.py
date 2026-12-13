"""Turns a test into the words a reader sees."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pytest

# How a parameter value reads; ``None`` leaves it out.
_PARAMS = {
    "chromium": None,
    "small": "small window",
    "big": "big window",
    "Light": "Light theme",
    "Dark": "Dark theme",
    "light": "Windows set to light",
    "dark": "Windows set to dark",
    "": "empty",
    "1234567": "7 characters",
    "1": "first question",
    "2": "second question",
    "3": "third question",
}


def _first_line(text: str | None) -> str:
    return (text or "").strip().split("\n")[0].rstrip(".")


def _describe(item: pytest.Function) -> tuple[str, str]:
    """The area and the description of a test, from its docstrings."""
    area = _first_line(item.module.__doc__) or item.module.__name__
    name = _first_line(item.function.__doc__)
    name = name or item.originalname.removeprefix("test_").replace("_", " ").capitalize()

    callspec = getattr(item, "callspec", None)
    values = [str(value) for value in callspec.params.values()] if callspec else []
    details = [detail for value in values if (detail := _PARAMS.get(value, value))]
    if details:
        name = f"{name} ({', '.join(details)})"
    return area, name
