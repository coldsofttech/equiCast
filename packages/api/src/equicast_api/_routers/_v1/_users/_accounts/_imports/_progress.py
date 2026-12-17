"""How far a running import preview is, so a client can show it."""

from __future__ import annotations

from collections.abc import Callable
from functools import cache
from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, Path

from equicast_api._schemas._v1 import ImportProgressResponse
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from threading import Lock

_router = APIRouter()

_MAX_RUNS = 100  # a preview removes its own entry; this only bounds the unexpected


@cache
def _lock() -> Lock:
    from threading import Lock

    return Lock()


_runs: dict[tuple[int, str], tuple[str, int, int]] = {}


def _reporter(user_id: int, progress_id: str) -> Callable[[str, int, int], None]:
    def report(stage: str, done: int, total: int) -> None:
        with _lock():
            _runs[(user_id, progress_id)] = (stage, done, total)
            while len(_runs) > _MAX_RUNS:
                del _runs[next(iter(_runs))]

    return report


def _forget(user_id: int, progress_id: str) -> None:
    with _lock():
        _runs.pop((user_id, progress_id), None)


@_router.get("/import-progress/{progress_id}", summary="Progress of an import preview or commit")
def import_progress(
    progress_id: Annotated[str, Path(max_length=40)], session: CurrentSession
) -> ImportProgressResponse:
    """Say how far the preview or commit sent with this `progress_id` is.

    `stage` is `rates` while exchange rates are looked up and `tickers` while symbols are, with
    `done` of `total` in that stage; a commit's stage is `saving`. It is `reading`, with no
    total, before the first lookup, and for an id that is not running.
    """
    with _lock():
        stage, done, total = _runs.get((session.user.id, progress_id), ("reading", 0, 0))
    return ImportProgressResponse.model_validate({"stage": stage, "done": done, "total": total})
