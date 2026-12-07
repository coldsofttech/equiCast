"""The hosts news thumbnails may be fetched from, learned from the news a vendor returns."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path
    from threading import Lock


@cache
def _lock() -> Lock:
    import threading

    return threading.Lock()


def _hosts_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/config/news.json``."""
    import os
    from pathlib import Path

    from equicast_market.config._settings import _APP_DIR, _COMPANY_DIR, _CONFIG_DIR, _HOSTS_FILE

    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / _COMPANY_DIR / _APP_DIR / _CONFIG_DIR / _HOSTS_FILE


def _host_of(url: str) -> str | None:
    """Return the hostname of an https address, or ``None`` for anything else.

    Plain http, missing hosts, ``localhost`` and IP addresses are all refused.
    """
    import ipaddress
    from urllib.parse import urlparse

    try:
        parts = urlparse(url)
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        return None
    if parts.scheme != "https" or not host or host == "localhost":
        return None
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return host
    return None


def _stored() -> set[str]:
    import json

    try:
        data = json.loads(_hosts_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    hosts = data.get("hosts") if isinstance(data, dict) else None
    return {host for host in hosts if isinstance(host, str)} if isinstance(hosts, list) else set()


def _allowed_hosts() -> frozenset[str]:
    """Return the built-in hosts together with every host learned so far."""
    from equicast_market.config._settings import _DEFAULT_HOSTS

    with _lock():
        return frozenset(_DEFAULT_HOSTS) | _stored()


def _remember_image_hosts(urls: Iterable[str]) -> None:
    """Add the hosts of these image addresses to the allowed list, if any are new.

    The list is best effort: a file that cannot be written is skipped, never raised.
    """
    import json

    from equicast_market.config._settings import _DEFAULT_HOSTS

    found = {host for url in urls if url and (host := _host_of(url))}
    with _lock():
        known = set(_DEFAULT_HOSTS) | _stored()
        if found <= known:
            return
        path = _hosts_path()
        temp = path.with_suffix(".tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"hosts": sorted((known | found) - set(_DEFAULT_HOSTS))}
            temp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temp.replace(path)
        except OSError:
            return
