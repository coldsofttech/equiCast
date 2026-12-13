#!/usr/bin/env python3
"""Write the OpenAPI document to packages/api/docs/openapi.json.

CI regenerates it and fails if it differs, so the committed contract always matches the code.
Usage: uv run python packages/api/scripts/export_openapi.py
"""

import json
import os
from pathlib import Path

# The contract does not depend on settings; avoid needing an API key to build the app.
os.environ.setdefault("EQUICAST_API_AUTH_MODE", "none")
os.environ["EQUICAST_API_DOCS_ENABLED"] = "true"

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "openapi.json"


def main() -> None:
    from equicast_api._main import create_app

    spec = create_app().openapi()
    OUTPUT.write_text(
        json.dumps(spec, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
