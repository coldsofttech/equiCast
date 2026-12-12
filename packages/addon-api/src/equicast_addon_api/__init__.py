"""The add-on API of equiCast: the contract between the product and its licensed add-ons."""

from equicast_addon_api._adapters import client_licensing, host_licensing
from equicast_addon_api._errors import AddonError, AddonLicenseError
from equicast_addon_api._licensing import Licensing
from equicast_addon_api._settings import JsonSettings
from equicast_addon_api._source import LicensingSource

__version__ = "1.0.0"
__all__ = [
    "AddonError",
    "AddonLicenseError",
    "JsonSettings",
    "Licensing",
    "LicensingSource",
    "__version__",
    "client_licensing",
    "host_licensing",
]
