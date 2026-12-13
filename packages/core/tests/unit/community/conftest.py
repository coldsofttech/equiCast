from __future__ import annotations

import json
from email.message import Message
from pathlib import Path
from typing import Any
from urllib.request import Request

import pytest


class Reply:
    """A stand-in for the object ``urlopen`` returns."""

    def __init__(self, body: bytes, etag: str | None = None) -> None:
        self.body = body
        self.headers = Message()
        if etag is not None:
            self.headers["ETag"] = etag
        self.read_sizes: list[int] = []

    def __enter__(self) -> Reply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        self.read_sizes.append(size)
        return self.body if size < 0 else self.body[:size]


class Server:
    """Replaces ``urlopen``: serves one reply or raises, and records each request."""

    def __init__(self) -> None:
        self.reply: Reply | None = None
        self.error: BaseException | None = None
        self.requests: list[tuple[Request, float | None]] = []

    def serve(self, payload: Any, etag: str | None = None) -> None:
        self.reply = Reply(json.dumps(payload).encode(), etag)

    def __call__(self, request: Request, timeout: float | None = None) -> Reply:
        self.requests.append((request, timeout))
        if self.error is not None:
            raise self.error
        assert self.reply is not None, "nothing to serve"
        return self.reply


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    fake = Server()
    monkeypatch.setattr("urllib.request.urlopen", fake)
    return fake


@pytest.fixture
def app_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Keep every cache file in a temporary folder."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "appdata"))
    return tmp_path / "appdata"


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
