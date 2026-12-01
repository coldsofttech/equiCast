"""Where the packages' log records go: one rotating file per package, set up by the API."""

import logging
import re
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from equicast.db.paths import default_log_dir

LOG_LEVELS = ("WARNING", "INFO", "DEBUG")
DEFAULT_LOG_LEVEL = "WARNING"
MAX_BYTES = 10 * 1024 * 1024
BACKUP_COUNT = 4
FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

logger = logging.getLogger("equicast.core")
logger.addHandler(logging.NullHandler())

# Logger name -> file. Loggers not listed under ``equicast.`` fall back to ``core.log``.
_FILES = {
    "equicast": "core.log",
    "equicast.market": "market.log",
    "equicast.metrics": "metrics.log",
    "equicast.screener": "screener.log",
    "equicast.api": "api.log",
    "equicast.desktop": "api.log",
    "uvicorn": "api.log",
    "fastapi": "api.log",
    "yfinance": "core.log",
    "urllib3": "core.log",
}
# These follow the global level; the libraries and third parties are held at WARNING.
_LEVELLED = ("equicast", "equicast.api", "equicast.desktop", "uvicorn", "fastapi")
_FIXED = ("equicast.market", "equicast.metrics", "equicast.screener", "yfinance", "urllib3")

_SECRET = re.compile(
    r"(?i)\b(password|passwd|pwd|token|secret|api[_-]?key|authorization)(\s*[=:]\s*)"
    r"(bearer\s+)?[^\s,;&\"']+"
)
_BEARER = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+")
_LONG_TOKEN = re.compile(r"\b[A-Za-z0-9_-]{32,}\b")
_MASK = "***"

_lock = threading.Lock()
_handlers: dict[str, logging.Handler] = {}


def redact(text: str) -> str:
    """Mask token-like and password-like strings."""
    text = _SECRET.sub(lambda m: f"{m.group(1)}{m.group(2)}{_MASK}", text)
    text = _BEARER.sub(f"Bearer {_MASK}", text)
    return _LONG_TOKEN.sub(_MASK, text)


class RedactionFilter(logging.Filter):
    """Mask secrets in a record's message and traceback before it is written."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(record.getMessage())
        record.args = None
        if record.exc_info and not record.exc_text:
            record.exc_text = redact(logging.Formatter().formatException(record.exc_info))
        return True


def _handler_for(path: Path) -> logging.Handler:
    """Return a rotating file handler, or a console one if the file cannot be written."""
    handler: logging.Handler
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8"):
            pass
        handler = RotatingFileHandler(
            path, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8", delay=True
        )
    except OSError:
        handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(FORMAT, DATE_FORMAT))
    handler.addFilter(RedactionFilter())
    return handler


def _normalise(level: str) -> int:
    name = level.upper()
    return getattr(logging, name if name in LOG_LEVELS else DEFAULT_LOG_LEVEL)


def setup_logging(level: str = DEFAULT_LOG_LEVEL, directory: Path | None = None) -> None:
    """Send each package's records to its file; call it once, from the API process only.

    Safe to call again: the earlier handlers are replaced. Without a writable folder the
    records go to the console instead and the app still starts.
    """
    folder = directory or default_log_dir()
    with _lock:
        _close_handlers()
        for name, file in _FILES.items():
            handler = _handlers.setdefault(file, _handler_for(folder / file))
            target = logging.getLogger(name)
            target.addHandler(handler)
            # The package files are separate: a record is written once, to its own file.
            target.propagate = False
    apply_level(level)


def apply_level(level: str) -> None:
    """Change the level of core, api and desktop at once, with no restart."""
    chosen = _normalise(level)
    for name in _LEVELLED:
        logging.getLogger(name).setLevel(chosen)
    for name in _FIXED:
        logging.getLogger(name).setLevel(logging.WARNING)


def _close_handlers() -> None:
    for name, file in _FILES.items():
        target = logging.getLogger(name)
        handler = _handlers.get(file)
        if handler is not None:
            target.removeHandler(handler)
    for handler in _handlers.values():
        handler.close()
    _handlers.clear()


def delete_logs(directory: Path | None = None) -> None:
    """Remove the rotated backups and empty the active files, for all log files.

    The handlers are closed first, because Windows will not delete an open file; they open the
    file again on the next record.
    """
    folder = directory or default_log_dir()
    with _lock:
        for handler in _handlers.values():
            handler.close()
        for file in set(_FILES.values()):
            for backup in range(1, BACKUP_COUNT + 1):
                (folder / f"{file}.{backup}").unlink(missing_ok=True)
            active = folder / file
            if active.exists():
                active.write_text("", encoding="utf-8")
