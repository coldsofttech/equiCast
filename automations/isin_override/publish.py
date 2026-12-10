"""Reply on the issue and open the pull request."""

from automations.common.cli import run
from automations.isin_override.overrides import LIST_PATH

BOT_NAME = "github-actions[bot]"
BOT_EMAIL = "41898282+github-actions[bot]@users.noreply.github.com"


def comment(issue: str, body: str) -> None:
    run("gh", "issue", "comment", issue, "--body", body)


def close_as_listed(issue: str) -> None:
    comment(issue, "This ISIN is already in the community list.")
    run("gh", "issue", "close", issue)


def open_pull_request(issue: str) -> None:
    """Commit the changed list on its own branch and ask for it to be merged."""
    branch = f"isin/issue-{issue}"
    run("git", "config", "user.name", BOT_NAME)
    run("git", "config", "user.email", BOT_EMAIL)
    run("git", "switch", "-c", branch)
    run("git", "add", LIST_PATH.as_posix())
    run("git", "commit", "-m", f"fix: add ISIN for issue #{issue} to the community list")
    run("git", "push", "--force", "origin", branch)
    body = (
        f"Adds the ISIN a maintainer provided on #{issue} to the community list.\n\nCloses #{issue}"
    )
    title = f"fix: add ISIN from issue #{issue}"
    url = run(
        "gh", "pr", "create", "--base", "main", "--head", branch, "--title", title, "--body", body
    )
    comment(issue, f"Opened {url}. Once merged, the desktop app picks it up on its next start.")
