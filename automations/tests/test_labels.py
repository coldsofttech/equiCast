from pathlib import Path

import pytest

from automations.labels import __main__ as labels


def test_every_listed_label_is_created_or_updated(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[tuple[str, ...]] = []
    monkeypatch.setattr(labels, "run", lambda *command: ran.append(command))
    labels.main(Path(__file__).parents[2] / ".github" / "labels.json")
    assert [command[3] for command in ran] == ["isin-missing", "ticker-missing"]
    assert all(command[:3] == ("gh", "label", "create") for command in ran)
    assert all(command[-1] == "--force" for command in ran)
