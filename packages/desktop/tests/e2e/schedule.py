"""How ``-n`` shares the end-to-end tests between workers.

Tests that share an app build on each other, so they must run on one worker, in order. xdist's own
``loadgroup`` cannot be used: with pytest 9.2 it ignores the groups.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

    import pytest

# The files in this folder share one app, each carrying on from the one before.
_SHARED = "specs/workflow/login/"


def scope_of(nodeid: str) -> str:
    """The group a test belongs to: its file, or the whole folder for the login files."""
    path = nodeid.split("::", 1)[0]
    return _SHARED if _SHARED in path else path


def make_scheduler(config: pytest.Config, log: Any) -> Any:
    # xdist ships no type information.
    from xdist.scheduler import LoadScopeScheduling  # type: ignore[import-untyped]

    class _GroupScheduling(LoadScopeScheduling):  # type: ignore[misc]
        def _split_scope(self, nodeid: str) -> str:
            return scope_of(nodeid)

    return _GroupScheduling(config, log)
