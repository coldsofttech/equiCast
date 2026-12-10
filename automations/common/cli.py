"""Run the command line tools an automation needs."""

import subprocess


def run(*command: str) -> str:
    """Run a command without a shell and return its output; raise if it fails.

    Arguments are passed as they are, so text from an issue or a comment is never interpreted.
    Errors go straight to the workflow log.
    """
    done = subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True)  # noqa: S603
    return done.stdout.strip()
