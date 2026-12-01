"""Fetching a company's icon from its website's domain."""

import re
from urllib.parse import quote, urlparse

from equicast_market.config import TIMEOUT_SECONDS
from equicast_market.errors import MarketDataError
from equicast_market.logs import logger

FAVICON_URL = "https://www.google.com/s2/favicons?domain={domain}&sz=64"
MAX_ICON_BYTES = 200_000
_DOMAIN = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def domain_of(website: str) -> str | None:
    """Return the host name of a website address, or ``None`` if it is not a valid one."""
    address = website if "//" in website else f"//{website}"
    try:
        host = (urlparse(address).hostname or "").lower()
    except ValueError:
        return None
    return host if _DOMAIN.match(host) else None


def fetch_favicon(website: str) -> bytes | None:
    """Return the icon image for a website, or ``None`` if its address is not valid.

    Raises:
        MarketDataError: If the icon service cannot be reached.
    """
    from urllib.request import urlopen

    domain = domain_of(website)
    if domain is None:
        return None
    url = FAVICON_URL.format(domain=quote(domain))
    try:
        # The scheme and host are fixed and the domain is validated, so this cannot be pointed
        # at another address.
        with urlopen(url, timeout=TIMEOUT_SECONDS) as reply:  # noqa: S310
            return bytes(reply.read(MAX_ICON_BYTES)) or None
    except OSError as exc:
        logger.warning("could not fetch the icon for %s: %s", domain, exc)
        raise MarketDataError("could not fetch the company icon") from exc
