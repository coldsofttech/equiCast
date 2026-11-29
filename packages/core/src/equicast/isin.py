"""Finding the ISIN of a security: the user's entry, then the community list, then the vendor."""

import json
import os
import re
import threading
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from equicast.config import catalog
from equicast.db.database import Database
from equicast.db.isin_overrides import IsinOverrideRepository
from equicast.db.paths import APP_DIR, COMPANY_DIR
from equicast.errors import ValidationError

_ISIN_SETTINGS = catalog.section("isin", catalog.ISIN)
COMMUNITY_URL: str = _ISIN_SETTINGS["community_url"]
ISSUES_URL: str = _ISIN_SETTINGS["issues_url"]
ISSUE_LABEL: str = _ISIN_SETTINGS["issue_label"]
CONFIG_DIR: str = _ISIN_SETTINGS["config_dir"]
CACHE_FILE: str = _ISIN_SETTINGS["cache_file"]
SEED_FILE = catalog.path("isin_overrides.json")
REPORT_TEMPLATE: str = _ISIN_SETTINGS["report_template"]
MAX_LIST_BYTES: int = _ISIN_SETTINGS["max_list_bytes"]
FETCH_TIMEOUT: int = _ISIN_SETTINGS["fetch_timeout"]
MAX_TICKER_LENGTH: int = _ISIN_SETTINGS["max_ticker_length"]
MAX_EXCHANGE_LENGTH: int = _ISIN_SETTINGS["max_exchange_length"]

_ISIN = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")


class IsinSource(StrEnum):
    """Where a resolved ISIN came from."""

    USER = "user"
    COMMUNITY = "community"
    PROVIDER = "provider"


@dataclass(frozen=True)
class ResolvedIsin:
    """An ISIN and the place it was found."""

    isin: str
    source: IsinSource


def community_cache_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/Config/isin_overrides.json``."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / COMPANY_DIR / APP_DIR / CONFIG_DIR / CACHE_FILE


def normalize_isin(isin: str) -> str:
    """Return the ISIN in upper case.

    Raises:
        ValidationError: If it is not a well-formed ISIN, checksum included.
    """
    isin = isin.strip().upper()
    if not _ISIN.fullmatch(isin) or not _checksum_ok(isin):
        raise ValidationError("isin must be a valid 12-character ISIN")
    return isin


def _checksum_ok(isin: str) -> bool:
    digits = "".join(str(int(char, 36)) for char in isin)
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char)
        if index % 2 == 1:
            value = value * 2 - 9 if value > 4 else value * 2
        total += value
    return total % 10 == 0


def _clean(ticker: str, exchange: str) -> tuple[str, str]:
    ticker, exchange = ticker.strip(), exchange.strip()
    if not ticker or len(ticker) > MAX_TICKER_LENGTH:
        raise ValidationError(f"ticker must be between 1 and {MAX_TICKER_LENGTH} characters")
    if len(exchange) > MAX_EXCHANGE_LENGTH:
        raise ValidationError(f"exchange must be at most {MAX_EXCHANGE_LENGTH} characters")
    return ticker, exchange


def _key(ticker: str, exchange: str) -> str:
    return f"{ticker.upper()}|{exchange.upper()}"


def _overrides_of(data: Any) -> dict[str, str]:
    overrides = data.get("overrides") if isinstance(data, dict) else None
    if not isinstance(overrides, dict):
        return {}
    return {
        key.upper(): isin.upper()
        for key, isin in overrides.items()
        if isinstance(key, str) and isinstance(isin, str) and _ISIN.fullmatch(isin.upper())
    }


class CommunityIsinList:
    """The ISINs the community has filled in, fetched from GitHub Pages and kept on disk.

    A copy shipped with the app is used until the first fetch succeeds, and a failed fetch
    never discards what was already stored.
    """

    def __init__(
        self,
        cache_path: Path | None = None,
        url: str = COMMUNITY_URL,
        seed_path: Path = SEED_FILE,
    ) -> None:
        self._path = cache_path or community_cache_path()
        self._url = url
        self._seed_path = seed_path
        self._lock = threading.Lock()
        self._overrides: dict[str, str] | None = None

    def lookup(self, ticker: str, exchange: str = "") -> str | None:
        """Return the community's ISIN for a ticker on an exchange, or ``None``.

        A ticker listed without an exchange matches any exchange.
        """
        overrides = self._loaded()
        return overrides.get(_key(ticker, exchange)) or overrides.get(_key(ticker, ""))

    def refresh(self) -> bool:
        """Fetch the list again; return whether a newer one was stored.

        Best effort: being offline, or the page being unreadable, leaves the stored list as is.
        """
        from urllib.error import HTTPError, URLError
        from urllib.request import Request, urlopen

        with self._lock:
            stored = self._read(self._path)
            headers = {"Accept": "application/json", "User-Agent": "equiCast"}
            if etag := (stored or {}).get("etag"):
                headers["If-None-Match"] = str(etag)
            try:
                request = Request(self._url, headers=headers)  # noqa: S310 - fixed https address
                with urlopen(request, timeout=FETCH_TIMEOUT) as response:  # noqa: S310
                    body = response.read(MAX_LIST_BYTES + 1)
                    etag = response.headers.get("ETag")
                if len(body) > MAX_LIST_BYTES:
                    return False
                data = json.loads(body)
            except HTTPError, URLError, OSError, ValueError:
                return False
            overrides = _overrides_of(data)
            version = data.get("version") if isinstance(data, dict) else None
            self._write({"etag": etag, "version": version, "overrides": overrides})
            self._overrides = overrides
            return True

    def _loaded(self) -> dict[str, str]:
        with self._lock:
            if self._overrides is None:
                data = self._read(self._path) or self._read(self._seed_path)
                self._overrides = _overrides_of(data)
            return self._overrides

    @staticmethod
    def _read(path: Path) -> dict[str, Any] | None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            return None
        return data if isinstance(data, dict) else None

    def _write(self, payload: dict[str, Any]) -> None:
        temp = self._path.with_suffix(".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temp.replace(self._path)
        except OSError:
            return


class IsinStore:
    """Resolve an ISIN through the user's overrides, the community list and the vendor, in order."""

    def __init__(
        self, path: Path | None = None, community: CommunityIsinList | None = None
    ) -> None:
        self._overrides = IsinOverrideRepository(Database(path))
        self._community = community or CommunityIsinList()

    def report_url(
        self,
        ticker: str,
        name: str = "",
        exchange: str = "",
        instrument_type: str = "",
        provider: str = "",
        isin: str = "",
    ) -> str:
        """Return a prefilled GitHub issue asking the community for a missing ISIN.

        Raises:
            ValidationError: If the ticker or exchange is invalid, or the ISIN is given but invalid.
        """
        return report_url(
            ticker, name, exchange, instrument_type, provider, normalize_isin(isin) if isin else ""
        )

    def refresh_community(self) -> bool:
        """Fetch the community list again; return whether a newer one was stored."""
        return self._community.refresh()

    def resolve(
        self, user_id: int, ticker: str, exchange: str = "", provider_isin: str = ""
    ) -> ResolvedIsin | None:
        """Return the ISIN and where it came from, or ``None`` if nobody knows it.

        Raises:
            ValidationError: If the ticker or exchange is too long, or the ticker is empty.
        """
        ticker, exchange = _clean(ticker, exchange)
        if isin := self._overrides.get(user_id, ticker, exchange):
            return ResolvedIsin(isin, IsinSource.USER)
        if isin := self._community.lookup(ticker, exchange):
            return ResolvedIsin(isin, IsinSource.COMMUNITY)
        if provider_isin:
            return ResolvedIsin(provider_isin, IsinSource.PROVIDER)
        return None

    def set_override(self, user_id: int, ticker: str, exchange: str, isin: str) -> str:
        """Store the user's own ISIN for a ticker on an exchange and return it normalized.

        Raises:
            ValidationError: If the ISIN, ticker or exchange is invalid.
        """
        ticker, exchange = _clean(ticker, exchange)
        isin = normalize_isin(isin)
        self._overrides.set(user_id, ticker, exchange, isin)
        return isin

    def clear_override(self, user_id: int, ticker: str, exchange: str = "") -> bool:
        """Remove the user's own ISIN; return whether there was one."""
        ticker, exchange = _clean(ticker, exchange)
        return self._overrides.delete(user_id, ticker, exchange)


def report_url(
    ticker: str,
    name: str = "",
    exchange: str = "",
    instrument_type: str = "",
    provider: str = "",
    isin: str = "",
) -> str:
    """Return the GitHub address of a prefilled issue asking the community for a missing ISIN.

    The title is ``[ISIN] <TICKER>.<EXCHANGE>: missing ISIN`` and the issue carries the
    ``isin-missing`` label, so reports can be told apart from other issues.
    """
    from urllib.parse import urlencode

    ticker, exchange = _clean(ticker, exchange)
    subject = f"{ticker}.{exchange}" if exchange else ticker
    body = (
        catalog.read_template(REPORT_TEMPLATE)
        .rstrip("\n")
        .format(
            ticker=_cell(ticker),
            name=_cell(name),
            exchange=_cell(exchange),
            instrument_type=_cell(instrument_type),
            provider=_cell(provider),
            isin=_cell(isin),
            unverified=(
                "The ISIN above was entered by a user and has not been verified.\n" if isin else ""
            ),
        )
    )
    query = urlencode(
        {
            "title": f"[ISIN] {subject}: missing ISIN",
            "labels": ISSUE_LABEL,
            "body": body,
        }
    )
    return f"{ISSUES_URL}?{query}"


def _cell(value: str) -> str:
    return " ".join(value.replace("|", "/").split()) or "-"
