"""Fetching a company's icon from its website's domain."""

import re
from urllib.parse import quote, urlparse

from equicast_market.errors import MarketDataError

FAVICON_URL = "https://www.google.com/s2/favicons?domain={domain}&sz=64"
MAX_ICON_BYTES = 200_000
TIMEOUT_SECONDS = 5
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
        raise MarketDataError("could not fetch the company icon") from exc


NEWS_IMAGE_HOSTS = ("media.zenfs.com", "s.yimg.com")
MAX_NEWS_IMAGE_BYTES = 3_000_000


def fetch_news_image(url: str) -> tuple[bytes, str] | None:
    """Return a news thumbnail and its content type, or ``None`` if the address is not allowed.

    Only images on the hosts that Yahoo Finance serves its thumbnails from are fetched.

    Raises:
        MarketDataError: If the image cannot be fetched.
    """
    from urllib.request import Request, urlopen

    try:
        parts = urlparse(url)
    except ValueError:
        return None
    if parts.scheme != "https" or parts.hostname not in NEWS_IMAGE_HOSTS:
        return None
    try:
        # The scheme and host are checked against a fixed list above.
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urlopen(request, timeout=TIMEOUT_SECONDS) as reply:  # noqa: S310
            kind = reply.headers.get_content_type()
            body = bytes(reply.read(MAX_NEWS_IMAGE_BYTES))
    except OSError as exc:
        raise MarketDataError("could not fetch the news image") from exc
    return (body, kind) if body and kind.startswith("image/") else None
