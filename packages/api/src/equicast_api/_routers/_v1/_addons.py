"""The screens of installed add-ons, served under ``/api/v1/addons``."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status
from fastapi.responses import FileResponse

from equicast_api._schemas._v1._addons import AddonUiList, AddonUiResponse

router = APIRouter(prefix="/addons", tags=["add-ons"])

# Set here because the system's own table of file types cannot be relied on.
_MEDIA_TYPES = {".js": "text/javascript", ".css": "text/css"}


@router.get("/ui", summary="List the add-on screens")
def list_addon_ui() -> AddonUiList:
    """Return the licensed add-ons that bring a screen, with their files and where they go."""
    from equicast import addon_ui

    return AddonUiList(
        items=[
            AddonUiResponse(
                name=ui.name, script=ui.script, style=ui.style or None, slots=list(ui.slots)
            )
            for ui in addon_ui()
        ]
    )


@router.get(
    "/ui/{name}/{path:path}",
    summary="Get a file of an add-on screen",
    response_class=FileResponse,
    responses={status.HTTP_404_NOT_FOUND: {"description": "No such file, or not licensed."}},
)
def get_addon_file(
    name: Annotated[str, Path(max_length=40, description="Add-on name.", examples=["heatmap"])],
    path: Annotated[str, Path(max_length=200, description="Script or stylesheet.")],
) -> FileResponse:
    """Return a script or stylesheet of a licensed add-on's screen."""
    from equicast import addon_ui_file

    file = addon_ui_file(name, path)
    if file is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no such add-on file")
    return FileResponse(file, media_type=_MEDIA_TYPES[file.suffix])
