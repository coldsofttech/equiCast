"""Fetching news thumbnails from hosts seen in a vendor's news."""

__all__ = ["fetch_news_image"]


def _resolves_publicly(host: str) -> bool:
    """Whether every address the host resolves to is a public one."""
    import ipaddress
    import socket

    try:
        found = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError:
        return False
    return bool(found) and all(ipaddress.ip_address(item[4][0]).is_global for item in found)


def fetch_news_image(url: str) -> tuple[bytes, str] | None:
    """Return a news thumbnail and its content type, or ``None`` if the address is not allowed.

    Only https images on hosts seen in the vendor's news, and that resolve to public addresses,
    are fetched.

    Raises:
        MarketDataError: If the image cannot be fetched.
    """
    from urllib.request import Request, urlopen

    from equicast_market._errors import MarketDataError
    from equicast_market._hosts import _allowed_hosts, _host_of
    from equicast_market._logs import _logger
    from equicast_market.config._settings import _MAX_NEWS_IMAGE_BYTES, _TIMEOUT_SECONDS

    host = _host_of(url)
    if host is None or host not in _allowed_hosts() or not _resolves_publicly(host):
        return None
    try:
        # The scheme and host are checked against the learned list above.
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urlopen(request, timeout=_TIMEOUT_SECONDS) as reply:  # noqa: S310
            kind = reply.headers.get_content_type()
            body = bytes(reply.read(_MAX_NEWS_IMAGE_BYTES))
    except OSError as exc:
        _logger.warning("could not fetch the news image from %s: %s", host, exc)
        raise MarketDataError("could not fetch the news image") from exc
    return (body, kind) if body and kind.startswith("image/") else None
