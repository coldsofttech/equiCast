"""The Screener's local data: every known security, with the figures last fetched for it.

It lives in its own SQLite file next to the app's database, because everything in it can be
fetched again: deleting the file only means the next refresh starts from scratch.
"""

from __future__ import annotations

from equicast.screener._store._facade._groups import _Groups
from equicast.screener._store._facade._maintenance import _Maintenance
from equicast.screener._store._facade._reads import _Reads
from equicast.screener._store._facade._writes import _Writes


class ScreenerStore(_Writes, _Reads, _Groups, _Maintenance):
    """Read and write the Screener's securities."""
