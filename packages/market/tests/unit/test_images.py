import socket
from typing import Any

import pytest

from equicast_market.images import _resolves_publicly

from .images_helpers import PUBLIC, _addrinfo, _isolated  # noqa: F401


def test_public_address_resolves_publicly() -> None:
    assert _resolves_publicly("media.zenfs.com") is True


@pytest.mark.parametrize(
    "address",
    ["127.0.0.1", "10.0.0.5", "192.168.1.10", "172.16.0.1", "169.254.169.254", "0.0.0.0"],  # noqa: S104
)
def test_private_address_does_not_resolve_publicly(
    monkeypatch: pytest.MonkeyPatch, address: str
) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo(address))
    assert _resolves_publicly("host.example.com") is False


def test_every_resolved_address_must_be_public(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo(PUBLIC, "10.0.0.5"))
    assert _resolves_publicly("host.example.com") is False


def test_several_public_addresses_are_fine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo(PUBLIC, "8.8.8.8"))
    assert _resolves_publicly("host.example.com") is True


def test_ipv6_loopback_is_not_public(monkeypatch: pytest.MonkeyPatch) -> None:
    found = [(socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("::1", 443, 0, 0))]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: found)
    assert _resolves_publicly("host.example.com") is False


def test_no_addresses_is_not_public(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [])
    assert _resolves_publicly("host.example.com") is False


def test_a_failed_lookup_is_not_public(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object, **kwargs: object) -> list[tuple[Any, ...]]:
        raise socket.gaierror("no such host")

    monkeypatch.setattr(socket, "getaddrinfo", fail)
    assert _resolves_publicly("nope.example.com") is False


def test_lookup_asks_for_the_https_port(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[Any, ...]] = []

    def record(*args: Any, **kwargs: Any) -> list[tuple[Any, ...]]:
        seen.append((args, kwargs))
        return _addrinfo(PUBLIC)

    monkeypatch.setattr(socket, "getaddrinfo", record)
    _resolves_publicly("media.zenfs.com")
    assert seen[0][0] == ("media.zenfs.com", 443)
    assert seen[0][1] == {"type": socket.SOCK_STREAM}
