"""The license of the Pro add-ons, served under ``/api/v1/license``."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, HTTPException, status

from equicast_api._schemas._v1._license import (
    LicenseKey,
    LicenseRequestResponse,
    LicenseResponse,
    LicenseTypeChoice,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

    from equicast import LicenseInfo

router = APIRouter(prefix="/license", tags=["license"])

_NO_ADDONS: dict[int | str, dict[str, Any]] = {
    status.HTTP_409_CONFLICT: {"description": "No add-ons installed."}
}


@contextmanager
def _license_errors() -> Iterator[None]:
    """Turn licensing errors into HTTP errors."""
    from equicast import NoAddonsError, ValidationError

    try:
        yield
    except NoAddonsError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error
    except ValidationError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)) from error


def _response(info: LicenseInfo) -> LicenseResponse:
    from dataclasses import asdict

    return LicenseResponse.model_validate(asdict(info))


@router.get("", summary="Get the license status")
def get_license() -> LicenseResponse:
    """Return the installed add-ons and what the license unlocks."""
    from equicast import license_status

    return _response(license_status())


@router.put("", summary="Install a license key", responses=_NO_ADDONS)
def put_license(body: LicenseKey) -> LicenseResponse:
    """Install a Trial or Pro key. A key that unlocks nothing on this device is refused (422)."""
    from equicast import set_license

    with _license_errors():
        return _response(set_license(body.key))


@router.delete("", summary="Remove the license key", responses=_NO_ADDONS)
def delete_license() -> LicenseResponse:
    """Remove the installed key, which locks the Pro features again."""
    from equicast import remove_license

    with _license_errors():
        return _response(remove_license())


@router.post("/request", summary="Prepare a license request")
def request_new_license(body: LicenseTypeChoice) -> LicenseRequestResponse:
    """Return this device's ID and how to ask for a license. It needs no add-ons."""
    from dataclasses import asdict

    from equicast import request_license

    with _license_errors():
        return LicenseRequestResponse.model_validate(asdict(request_license(body.type)))
