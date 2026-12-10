"""Path parameters shared by the import routes."""

from typing import Annotated

from fastapi import Path

_ImportId = Annotated[str, Path(max_length=64, description="The id of a previewed import.")]
_RunId = Annotated[int, Path(ge=1, description="The id of a confirmed import.")]
