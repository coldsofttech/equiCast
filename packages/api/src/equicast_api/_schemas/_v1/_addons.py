"""The screens of installed add-ons."""

from pydantic import BaseModel, Field


class AddonUiResponse(BaseModel):
    name: str = Field(description="Add-on name.")
    script: str = Field(description="Script to import, relative to the add-on's files.")
    style: str | None = Field(description="Stylesheet to link, if it has one.")
    slots: list[str] = Field(description="The places in the app the add-on fills.")


class AddonUiList(BaseModel):
    items: list[AddonUiResponse]
