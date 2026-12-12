from __future__ import annotations

import pytest

from equicast_addon_api import AddonError, AddonLicenseError


def test_error_joins_message_and_hint() -> None:
    error = AddonError("No licence.", "Set one in Settings.")
    assert str(error) == "No licence. Set one in Settings."
    assert (error.message, error.hint) == ("No licence.", "Set one in Settings.")


def test_hint_is_optional() -> None:
    assert str(AddonError("No licence.")) == "No licence."


def test_license_error_is_an_addon_error() -> None:
    with pytest.raises(AddonError):
        raise AddonLicenseError("No licence.")
