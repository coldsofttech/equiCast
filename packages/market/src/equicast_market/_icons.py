"""Fetching a company's icon from its website's domain."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from re import Pattern


@cache
def _domain_pattern() -> Pattern[str]:
    import re

    return re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def _domain_of(website: str) -> str | None:
    """Return the host name of a website address, or ``None`` if it is not a valid one."""
    from urllib.parse import urlparse

    address = website if "//" in website else f"//{website}"
    try:
        host = (urlparse(address).hostname or "").lower()
    except ValueError:
        return None
    return host if _domain_pattern().match(host) else None


def _fetch_favicon(website: str) -> bytes | None:
    """Return the icon image for a website, or ``None`` if its address is not valid.

    Raises:
        MarketDataError: If the icon service cannot be reached.
    """
    from urllib.parse import quote
    from urllib.request import urlopen

    from equicast_market._errors import MarketDataError
    from equicast_market._logs import _logger
    from equicast_market.config._settings import _FAVICON_URL, _MAX_ICON_BYTES, _TIMEOUT_SECONDS

    domain = _domain_of(website)
    if domain is None:
        return None
    url = _FAVICON_URL.format(domain=quote(domain))
    try:
        # The scheme and host are fixed and the domain is validated, so this cannot be pointed
        # at another address.
        with urlopen(url, timeout=_TIMEOUT_SECONDS) as reply:  # noqa: S310
            return bytes(reply.read(_MAX_ICON_BYTES)) or None
    except OSError as exc:
        _logger.warning("could not fetch the icon for %s: %s", domain, exc)
        raise MarketDataError("could not fetch the company icon") from exc
