"""Log entries from the desktop UI, and the log settings, served under ``/api/v1/logs``."""

import logging
import threading
import time
from collections import deque
from functools import lru_cache
from typing import Annotated

from equicast import LOG_LEVELS, AppSettingsStore
from fastapi import APIRouter, Depends, HTTPException, Response, status

from equicast_api.schemas.v1.logs import LogEntryRequest, LogLevelRequest, LogLevelResponse

router = APIRouter(prefix="/logs", tags=["logs"])

logger = logging.getLogger("equicast.desktop")

RATE_WINDOW_SECONDS = 60
RATE_LIMIT = 60
_recent: deque[float] = deque()
_lock = threading.Lock()


@lru_cache
def get_app_settings() -> AppSettingsStore:
    """Return the app-wide settings, created once per process in the user's app data folder."""
    return AppSettingsStore()


AppSettings = Annotated[AppSettingsStore, Depends(get_app_settings)]


def _allow() -> bool:
    """Whether another entry fits under the limit of ``RATE_LIMIT`` a minute."""
    now = time.monotonic()
    with _lock:
        while _recent and now - _recent[0] > RATE_WINDOW_SECONDS:
            _recent.popleft()
        if len(_recent) >= RATE_LIMIT:
            return False
        _recent.append(now)
        return True


def _one_line(text: str) -> str:
    return text.replace("\r", " ").replace("\n", " ")


@router.post(
    "",
    summary="Record a problem from the desktop UI",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={status.HTTP_429_TOO_MANY_REQUESTS: {"description": "Too many entries a minute."}},
)
def add_log_entry(body: LogEntryRequest) -> Response:
    """Write a WARNING-or-above entry from the UI to the log, under ``equicast.desktop``."""
    if not _allow():
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="too many log entries")
    message = _one_line(body.message)
    if body.source:
        message = f"[{_one_line(body.source)}] {message}"
    if body.stack:
        message = f"{message}\n{body.stack}"
    logger.log(getattr(logging, body.level), "%s", message)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/level", summary="Get the log level")
def get_log_level(settings: AppSettings) -> LogLevelResponse:
    """Return the level core, the API and the desktop UI log at."""
    return LogLevelResponse(level=settings.log_level, levels=list(LOG_LEVELS))  # type: ignore[arg-type]


@router.put(
    "/level",
    summary="Choose the log level",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def set_log_level(body: LogLevelRequest, settings: AppSettings) -> Response:
    """Change the level for everyone using the app; it applies at once, with no restart."""
    settings.set_log_level(body.level)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "",
    summary="Delete the log files",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_logs(settings: AppSettings) -> Response:
    """Remove the rotated backups and empty the active files of every log."""
    settings.delete_logs()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
