"""Models for ``/api/v1/license``."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LicenseKey(BaseModel):
    key: str = Field(min_length=1, max_length=10_000, description="The license key.")


class LicenseTypeChoice(BaseModel):
    type: str = Field(max_length=32, description="One of the license types, such as ``trial``.")


class LicenseTypeResponse(BaseModel):
    id: str
    name: str


class LicensedFeatureResponse(BaseModel):
    id: str
    name: str
    unlocked: bool


class LicenseResponse(BaseModel):
    addons_installed: bool
    active: bool = Field(description="Whether the license unlocks any installed add-on.")
    type: Literal["trial", "pro"] | None = None
    status: str | None = Field(default=None, description="Such as ``ok`` or ``expired``.")
    detail: str = ""
    expires: datetime | None = None
    features: list[LicensedFeatureResponse]
    types: list[LicenseTypeResponse] = Field(description="The license types that can be asked for.")


class LicenseRequestResponse(BaseModel):
    type: str
    device_hash: str
    email: str
    subject: str
    message: str
