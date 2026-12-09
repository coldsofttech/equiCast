"""The packages that make up the equicast wheel: core and the four it bundles."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

_CORE = Path(__file__).resolve().parents[1]
_PACKAGES = _CORE.parent
# An sdist can't hold the sibling packages, so ``setup.py sdist`` copies them here.
BUNDLED = "_bundled"


def _source(folder: str, name: str) -> Path:
    sibling = _PACKAGES / folder / "src" / name
    return sibling if sibling.is_dir() else _CORE / BUNDLED / name


@dataclass(frozen=True)
class Module:
    """One importable package, built into its own extension module."""

    name: str
    source: Path


MODULES: tuple[Module, ...] = tuple(
    Module(name, _source(folder, name))
    for folder, name in (
        ("core", "equicast"),
        ("integrations", "equicast_integrations"),
        ("market", "equicast_market"),
        ("metrics", "equicast_metrics"),
        ("screener", "equicast_screener"),
    )
)
