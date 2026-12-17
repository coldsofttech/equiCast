"""Small file helpers shared across the package."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


def _write_json_atomic(path: Path, payload: Any) -> None:
    """Write ``payload`` as JSON so readers see the old file or the new one, never half of it.

    Raises:
        OSError: If the folder or the file cannot be written.
    """
    import json

    temp = path.with_suffix(".tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temp.replace(path)


def _http_get(
    url: str, timeout: float, limit: int, headers: dict[str, str] | None = None
) -> tuple[bytes, str, str | None]:
    """Fetch an address the caller has already vetted; return its body, content type and ETag.

    At most ``limit`` bytes of the body are read.

    Raises:
        OSError: If the address cannot be fetched (``URLError`` and ``HTTPError`` are ``OSError``).
    """
    from urllib.request import Request, urlopen

    # Callers pass fixed https addresses or ones checked against an allowlist.
    target = Request(url, headers=headers) if headers else url  # noqa: S310
    with urlopen(target, timeout=timeout) as reply:  # noqa: S310
        body = bytes(reply.read(limit))
        return body, reply.headers.get_content_type(), reply.headers.get("ETag")
