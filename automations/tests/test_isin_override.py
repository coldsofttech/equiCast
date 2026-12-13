import json
from pathlib import Path

import pytest

from automations.isin_override import __main__ as flow
from automations.isin_override import publish
from automations.isin_override.command import parse_command
from automations.isin_override.overrides import apply, parse_title, reported_isin

VALID = "US0378331005"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "pages" / "isin-overrides.json"
    path.parent.mkdir()
    path.write_text('{"version": 0, "overrides": {}}', encoding="utf-8")
    monkeypatch.setenv("ISSUE", "7")
    monkeypatch.setenv("TITLE", "[ISIN] aapl.nms: missing ISIN")
    monkeypatch.setenv("BODY", f"| ISIN (if known) | {VALID} |")
    return path


@pytest.fixture
def commands(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...]]:
    ran: list[tuple[str, ...]] = []

    def fake(*command: str) -> str:
        ran.append(command)
        return "https://example.test/pr/1"

    monkeypatch.setattr(publish, "run", fake)
    return ran


@pytest.mark.parametrize(
    ("comment", "expected"),
    [
        ("/isin", ""),
        (f"/isin {VALID}\r\nthanks", VALID),
        ("/isinx", None),
        ("see /isin", None),
    ],
)
def test_parse_command(comment: str, expected: str | None) -> None:
    assert parse_command(comment) == expected


def test_parse_title_allows_no_exchange() -> None:
    assert parse_title("[ISIN] vusa: missing ISIN") == ("VUSA", "")
    with pytest.raises(ValueError, match="title does not follow"):
        parse_title("missing ISIN")


def test_reported_isin_needs_the_table_row() -> None:
    with pytest.raises(ValueError, match="no reported ISIN"):
        reported_isin("nothing here")


def test_apply_bumps_the_version_only_on_change(repo: Path) -> None:
    assert apply(repo, "AAPL", "NMS", VALID.lower())
    assert not apply(repo, "AAPL", "NMS", VALID)
    assert json.loads(repo.read_text(encoding="utf-8")) == {
        "version": 1,
        "overrides": {"AAPL|NMS": VALID},
    }


def test_apply_rejects_a_wrong_check_digit(repo: Path) -> None:
    with pytest.raises(ValueError, match="not a valid ISIN"):
        apply(repo, "AAPL", "NMS", "US0378331004")


def test_flow_opens_a_pull_request(
    repo: Path, commands: list[tuple[str, ...]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("COMMENT", "/isin")
    assert flow.main() == 0
    assert ("git", "push", "--force", "origin", "isin/issue-7") in commands
    assert commands[-1][:4] == ("gh", "issue", "comment", "7")
    assert "https://example.test/pr/1" in commands[-1][-1]


def test_flow_closes_an_issue_already_listed(
    repo: Path, commands: list[tuple[str, ...]], monkeypatch: pytest.MonkeyPatch
) -> None:
    apply(repo, "AAPL", "NMS", VALID)
    monkeypatch.setenv("COMMENT", "/isin")
    assert flow.main() == 0
    assert commands[-1] == ("gh", "issue", "close", "7")


def test_flow_reports_a_bad_isin(
    repo: Path, commands: list[tuple[str, ...]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("COMMENT", "/isin nonsense")
    assert flow.main() == 1
    assert len(commands) == 1
    assert commands[0][-1].startswith("Could not add this ISIN: error: not a valid ISIN")


def test_flow_ignores_other_comments(
    repo: Path, commands: list[tuple[str, ...]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("COMMENT", "/isinx")
    assert flow.main() == 0
    assert commands == []
