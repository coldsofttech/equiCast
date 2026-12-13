import os
import subprocess
import sys
from pathlib import Path

import httpx2 as httpx


def test_documented_requests_never_cause_server_errors(base_url: str, client: httpx.Client) -> None:
    """Schemathesis generates requests from the OpenAPI document and checks for 5xx responses.

    It is given a signed-in user's token, which also stops it signing up a user of its own.
    """
    name = "schemathesis.exe" if sys.platform == "win32" else "schemathesis"
    command = [
        str(Path(sys.executable).parent / name),
        "run",
        f"{base_url}/openapi.json",
        "--checks",
        "not_a_server_error",
        "--max-examples",
        "25",
        # Some requests look a symbol up at the market provider, which can take over the 10 s default.
        "--request-timeout",
        "60",
        "--header",
        f"Authorization: {client.headers['Authorization']}",
        "--no-color",
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )

    assert result.returncode == 0, result.stdout + result.stderr
