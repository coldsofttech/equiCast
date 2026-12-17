"""The reply to an icon request: the image, its ETag and how long a browser may keep it."""

from fastapi import HTTPException, Response, status

# A found icon is kept as long as the market database keeps it; a missing one is asked again daily.
_FOUND_MAX_AGE = 2_592_000
_MISSING_MAX_AGE = 86_400


def _same_tag(sent: str | None, tag: str) -> bool:
    """Return whether an ``If-None-Match`` header names this tag."""
    if not sent:
        return False
    wanted = [part.strip().removeprefix("W/") for part in sent.split(",")]
    return "*" in wanted or tag in wanted


def icon_reply(image: bytes | None, if_none_match: str | None) -> Response:
    """Return the icon, or 304 if the caller already has it.

    Raises:
        HTTPException: 404 if there is no icon.
    """
    if image is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail="no icon for this website",
            headers={"Cache-Control": f"max-age={_MISSING_MAX_AGE}"},
        )
    import hashlib

    tag = f'"{hashlib.sha256(image).hexdigest()[:32]}"'
    headers = {"Cache-Control": f"max-age={_FOUND_MAX_AGE}", "ETag": tag}
    if _same_tag(if_none_match, tag):
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)
    return Response(image, media_type="image/png", headers=headers)
