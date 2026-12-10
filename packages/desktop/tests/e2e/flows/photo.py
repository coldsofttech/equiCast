"""The profile photo, and the places it is shown."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from tests.e2e.flows.profile import details_card

if TYPE_CHECKING:
    from playwright.sync_api import FilePayload, Locator, Page

# What an element's style holds once it has a photo.
HAS_PHOTO = re.compile(r"url\(")


def _png(size: int = 8) -> bytes:
    """A small solid square, made here so that no picture file has to be kept."""
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        checksum = struct.pack(">I", zlib.crc32(kind + data))
        return struct.pack(">I", len(data)) + kind + data + checksum

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    pixels = (b"\x00" + b"\x20\x80\xc0" * size) * size
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )


def _choose(page: Page, file: FilePayload) -> None:
    details_card(page).locator("input[type=file]").set_input_files(file)


def choose_photo(page: Page) -> None:
    _choose(page, {"name": "photo.png", "mimeType": "image/png", "buffer": _png()})


def choose_unreadable_photo(page: Page) -> None:
    _choose(page, {"name": "notes.png", "mimeType": "image/png", "buffer": b"not an image"})


def preview(page: Page) -> Locator:
    return details_card(page).locator(".profile-avatar")


def initials(page: Page) -> Locator:
    return details_card(page).locator(".profile-initials")


def dock_avatar(page: Page) -> Locator:
    return page.get_by_role("button", name="Account menu").locator(".avatar")
