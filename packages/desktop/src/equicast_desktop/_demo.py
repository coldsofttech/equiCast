"""A throwaway data folder for ``--demo``."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

_PREFIX = "equicast-demo-"


@contextmanager
def _demo_data() -> Iterator[Path]:
    """Point ``%LOCALAPPDATA%`` at a new temporary folder, and delete it on the way out.

    The database, license, logs and caches all live under that variable, so nothing of the user's
    own is read or changed. A file still open is left behind for Windows to clean up.
    """
    import logging
    import os
    import shutil
    import tempfile
    from pathlib import Path

    folder = Path(tempfile.mkdtemp(prefix=_PREFIX))
    before = os.environ.get("LOCALAPPDATA")
    os.environ["LOCALAPPDATA"] = str(folder)
    try:
        yield folder
    finally:
        if before is None:
            del os.environ["LOCALAPPDATA"]
        else:
            os.environ["LOCALAPPDATA"] = before
        logging.shutdown()  # Windows cannot delete a log file that is still open.
        shutil.rmtree(folder, ignore_errors=True)
