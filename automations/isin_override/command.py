"""Read the `/isin` command from an issue comment."""


def parse_command(comment: str) -> str | None:
    """Return the ISIN after `/isin`, an empty string if none, or None if it is not the command.

    Only the first line counts.
    """
    first = comment.split("\n", 1)[0].replace("\r", "")
    if first != "/isin" and not first.startswith("/isin "):
        return None
    words = first.split()
    return words[1] if len(words) > 1 else ""
