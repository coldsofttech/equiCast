"""The one-page summary."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable
    from typing import Any

_SLOWEST = 5

# The order the sections are shown in.
_SECTIONS = {"failed": "Failed", "skipped": "Skipped", "passed": "Passed"}
_MARKS = {"failed": "&#10008;", "skipped": "&#8211;", "passed": "&#10004;"}

_STYLE = """
body { font: 16px/1.5 system-ui, sans-serif; max-width: 48rem; margin: 2rem auto; padding: 0 1rem; }
ul { list-style: none; padding: 0; }
li { margin: .25rem 0; }
.failed { color: #b00020; }
.passed { color: #1b6e20; }
.skipped { color: #6b6b6b; }
.time { color: #6b6b6b; font-size: .875em; }
.why { color: #333; margin-left: 1.5rem; white-space: pre-wrap; }
"""


def _time(seconds: float) -> str:
    return f'<span class="time">{seconds:.2f} s</span>'


def _item(result: dict[str, Any]) -> str:
    from html import escape

    outcome = result["outcome"]
    why = f'<div class="why">{escape(result["why"])}</div>' if result["why"] else ""
    mark = f'<span class="{outcome}">{_MARKS[outcome]}</span>'
    return f"<li>{mark} {escape(result['name'])} {_time(result['seconds'])}{why}</li>"


def _section(outcome: str, results: list[dict[str, Any]]) -> str:
    from html import escape

    areas: dict[str, list[str]] = {}
    for result in results:
        areas.setdefault(result["area"], []).append(_item(result))
    body = "".join(
        f"<h3>{escape(area)}</h3><ul>{''.join(items)}</ul>" for area, items in areas.items()
    )
    return f'<h2 class="{outcome}">{_SECTIONS[outcome]} ({len(results)})</h2>{body}'


def _slowest(results: list[dict[str, Any]]) -> str:
    from html import escape

    longest = sorted(results, key=lambda result: result["seconds"], reverse=True)[:_SLOWEST]
    items = "".join(
        f"<li>{_time(r['seconds'])} {escape(r['area'])}: {escape(r['name'])}</li>" for r in longest
    )
    return f"<h2>Slowest</h2><ul>{items}</ul>" if items else ""


def _render(results: Iterable[dict[str, Any]]) -> str:
    """The summary as an HTML document."""
    results = list(results)
    grouped = {key: [r for r in results if r["outcome"] == key] for key in _SECTIONS}
    counts = ", ".join(f"{len(found)} {key}" for key, found in grouped.items() if found)
    sections = "".join(_section(key, found) for key, found in grouped.items() if found)
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        f"<title>Desktop app tests</title><style>{_STYLE}</style></head><body>"
        f"<h1>Desktop app tests: {counts or 'nothing ran'}</h1>"
        f"<p>Total test time: {_time(sum(r['seconds'] for r in results))}</p>"
        f"{_slowest(results)}{sections}</body></html>"
    )
