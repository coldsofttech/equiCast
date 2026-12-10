"""Stand-ins for Cornea's ``Shell`` and the embedded API, so no WebView2 or server is needed."""

from typing import Any

from fastapi import APIRouter, FastAPI


class FakeShell:
    """Records how the app wired Cornea, and what it was asked to run."""

    instances: list[FakeShell] = []  # noqa: RUF012

    def __init__(self, source: Any, **options: Any) -> None:
        self.source = source
        self.options = options
        self.app = FastAPI()
        self.actions: dict[str, Any] = {}
        self.run_kwargs: dict[str, Any] | None = None
        FakeShell.instances.append(self)

    def action(self, name: str) -> Any:
        def register(function: Any) -> Any:
            self.actions[name] = function
            return function

        return register

    def run(self, **kwargs: Any) -> None:
        self.run_kwargs = kwargs


class FakeApi:
    """Records the apps the API was installed into."""

    def __init__(self) -> None:
        self.router = APIRouter()
        self.installed: list[FastAPI] = []

    def install(self, app: FastAPI) -> None:
        self.installed.append(app)
