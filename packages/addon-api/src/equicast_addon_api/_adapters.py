"""The adapters ``bundlery.toml`` names as ``host_adapter`` and ``client_adapter``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_addon_api._licensing import Licensing

if TYPE_CHECKING:
    from equicast_addon_api._source import LicensingSource


def host_licensing(host: LicensingSource | None, addon_id: str) -> Licensing:
    """Return licensing for use inside an add-on, from the host object equiCast passed it.

    Every add-on shares one settings store, so a bundle's licence is set once. ``addon_id`` is
    part of the adapter contract and is not used.
    """
    return Licensing(host)


def client_licensing(client: LicensingSource | None, addon_id: str) -> Licensing:
    """Return licensing for the client object on which a licence is set.

    It reads and writes the same store as :func:`host_licensing`.
    """
    return Licensing(client)
