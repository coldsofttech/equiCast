"""Finding the ISIN of a security: the user's entry, then the community list, then the vendor."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from equicast.community.isin import ISIN_PATTERN, CommunityIsinList
from equicast.config import catalog
from equicast.db.database import Database
from equicast.db.isin_overrides import IsinOverrideRepository
from equicast.errors import ValidationError

_ISIN_SETTINGS = catalog.section("isin", catalog.ISIN)
ISSUES_URL: str = _ISIN_SETTINGS["issues_url"]
ISSUE_LABEL: str = _ISIN_SETTINGS["issue_label"]
REPORT_TEMPLATE: str = _ISIN_SETTINGS["report_template"]
MAX_TICKER_LENGTH: int = _ISIN_SETTINGS["max_ticker_length"]
MAX_EXCHANGE_LENGTH: int = _ISIN_SETTINGS["max_exchange_length"]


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


def normalize_isin(isin: str) -> str:
    """Return the ISIN in upper case.

    Raises:
        ValidationError: If it is not a well-formed ISIN, checksum included.
    """
    isin = isin.strip().upper()
    if not ISIN_PATTERN.fullmatch(isin) or not _checksum_ok(isin):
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
