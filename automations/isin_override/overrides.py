"""The community ISIN list that GitHub Pages serves to the desktop app.

Entries are keyed ``TICKER|EXCHANGE``; the exchange may be empty. Every change bumps ``version``.
"""

import json
import re
from pathlib import Path

LIST_PATH = Path("pages/isin-overrides.json")
ISIN = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")
REPORTED = re.compile(r"^\|\s*ISIN \(if known\)\s*\|\s*([A-Za-z0-9]{12})\s*\|\s*$", re.MULTILINE)
TITLE = re.compile(r"^\[ISIN\] (?P<ticker>[^.\s:]+)(?:\.(?P<exchange>[^\s:]+))?: missing ISIN$")


def checksum_ok(isin: str) -> bool:
    """Return whether the ISIN's check digit is right."""
    digits = "".join(str(int(char, 36)) for char in isin)
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char)
        if index % 2 == 1:
            value = value * 2 - 9 if value > 4 else value * 2
        total += value
    return total % 10 == 0


def parse_title(title: str) -> tuple[str, str]:
    """Return the ticker and exchange named by an ``[ISIN] TICKER.EXCHANGE: missing ISIN`` title."""
    match = TITLE.fullmatch(title.strip())
    if match is None:
        raise ValueError(f"title does not follow '[ISIN] TICKER.EXCHANGE: missing ISIN': {title!r}")
    return match["ticker"].upper(), (match["exchange"] or "").upper()


def reported_isin(body: str) -> str:
    """Return the ISIN a user entered in the issue body's table."""
    match = REPORTED.search(body)
    if match is None:
        raise ValueError("the issue has no reported ISIN; reply `/isin <ISIN>` with the right one")
    return match[1]


def apply(path: Path, ticker: str, exchange: str, isin: str) -> bool:
    """Write the ISIN into the list; return whether anything changed."""
    isin = isin.strip().upper()
    if not ISIN.fullmatch(isin) or not checksum_ok(isin):
        raise ValueError(f"not a valid ISIN: {isin!r}")
    data = json.loads(path.read_text(encoding="utf-8"))
    key = f"{ticker}|{exchange}"
    if data["overrides"].get(key) == isin:
        return False
    data["overrides"][key] = isin
    data["overrides"] = dict(sorted(data["overrides"].items()))
    data["version"] = int(data.get("version", 0)) + 1
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True
