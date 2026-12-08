"""The values in the .integrations.toml files beside this module, each read on first use."""

from __future__ import annotations

from functools import cache
from typing import Any


@cache
def _load(topic: str) -> dict[str, Any]:
    import tomllib
    from pathlib import Path

    file = Path(__file__).parent / f"{topic}.integrations.toml"
    return tomllib.loads(file.read_text(encoding="utf-8"))
