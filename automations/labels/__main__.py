"""Create or update the labels listed in .github/labels.json. Labels are never deleted."""

import json
from pathlib import Path

from automations.common.cli import run

LABELS_PATH = Path(".github/labels.json")


def main(path: Path = LABELS_PATH) -> None:
    for label in json.loads(path.read_text(encoding="utf-8")):
        run(
            "gh",
            "label",
            "create",
            label["name"],
            "--color",
            label["color"],
            "--description",
            label.get("description", ""),
            "--force",
        )
        print(f"label: {label['name']}")


if __name__ == "__main__":
    main()
