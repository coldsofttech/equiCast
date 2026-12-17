"""The icon reply: ETag, 304 and how long the icon may be kept."""

import pytest
from fastapi import HTTPException

from equicast_api._routers._v1._market._icon_reply import _same_tag, icon_reply

IMAGE = b"\x89PNG"


def _tag() -> str:
    return icon_reply(IMAGE, None).headers["etag"]


def test_an_icon_is_kept_for_thirty_days_with_a_tag() -> None:
    reply = icon_reply(IMAGE, None)
    assert (reply.status_code, reply.body) == (200, IMAGE)
    assert reply.headers["cache-control"] == "max-age=2592000"
    assert reply.media_type == "image/png"


def test_the_tag_is_the_same_for_the_same_image_and_differs_for_another() -> None:
    assert _tag() == _tag()
    assert icon_reply(b"other", None).headers["etag"] != _tag()


def test_a_caller_with_the_current_tag_gets_304_without_the_image() -> None:
    reply = icon_reply(IMAGE, _tag())
    assert (reply.status_code, reply.body) == (304, b"")
    assert reply.headers["etag"] == _tag()
    assert reply.headers["cache-control"] == "max-age=2592000"


def test_a_caller_with_an_old_tag_gets_the_image() -> None:
    assert icon_reply(IMAGE, '"old"').status_code == 200


def test_a_missing_icon_is_404_and_asked_again_after_a_day() -> None:
    with pytest.raises(HTTPException) as caught:
        icon_reply(None, None)
    assert caught.value.status_code == 404
    assert caught.value.headers == {"Cache-Control": "max-age=86400"}


@pytest.mark.parametrize(
    ("sent", "expected"),
    [
        (None, False),
        ("", False),
        ('"a"', True),
        ('W/"a"', True),
        ('"b", "a"', True),
        ("*", True),
        ('"b"', False),
    ],
)
def test_if_none_match_is_compared_to_the_tag(sent: str | None, expected: bool) -> None:
    assert _same_tag(sent, '"a"') is expected
