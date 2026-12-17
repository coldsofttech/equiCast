"""Company icons, one per domain, with a short memory of domains that have none."""

from __future__ import annotations

from typing import Any

from equicast.market._info._base import _Kept


def _image_of(row: Any) -> bytes | None:
    return bytes(row.image) if row.found and row.image else None


class _IconStore(_Kept):
    """The ``cache_icons`` table. A domain with no icon is kept too, but only briefly."""

    def _get(self, domain: str) -> tuple[bytes | None, bool] | None:
        """Return ``(image or None, still_fresh)``, or ``None`` if the domain was never looked up."""
        from equicast.market._db._models import _IconTable

        return self._read(_IconTable, domain, _image_of)

    def _put(self, domain: str, image: bytes | None, retry_in: float | None = None) -> None:
        """Keep an icon, or the fact that there is none, for ``retry_in`` seconds if given."""
        import time

        from equicast.market._db._models import _IconTable

        now = time.time()
        found = image is not None
        ttl = self._ttls.icon if found else self._ttls.icon_missing
        self._write(
            _IconTable(
                domain=domain,
                image=image,
                found=found,
                fetched_at=now,
                expires_at=now + (ttl if retry_in is None else retry_in),
            )
        )

    def _clear(self) -> None:
        from equicast.market._db._models import _IconTable

        self._wipe(_IconTable)
