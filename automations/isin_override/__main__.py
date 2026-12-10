"""Handle a `/isin` reply on an ``isin-missing`` issue.

Run by isin-override.yml. `/isin` accepts the ISIN the user reported in the issue body and
`/isin <ISIN>` uses that one instead. Reads ISSUE, TITLE, BODY and COMMENT from the environment.
"""

import os
import sys

from automations.isin_override import publish
from automations.isin_override.command import parse_command
from automations.isin_override.overrides import LIST_PATH, apply, parse_title, reported_isin


def main() -> int:
    given = parse_command(os.environ["COMMENT"])
    if given is None:
        return 0
    issue = os.environ["ISSUE"]
    try:
        ticker, exchange = parse_title(os.environ["TITLE"])
        isin = given or reported_isin(os.environ.get("BODY", ""))
        changed = apply(LIST_PATH, ticker, exchange, isin)
    except ValueError as exc:
        publish.comment(issue, f"Could not add this ISIN: error: {exc}")
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if changed:
        publish.open_pull_request(issue)
    else:
        publish.close_as_listed(issue)
    return 0


if __name__ == "__main__":
    sys.exit(main())
