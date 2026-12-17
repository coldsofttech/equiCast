"""Finding the ISIN of a security: the user's entry, then the community list, then the vendor."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

    from equicast._db._database import Database
    from equicast.community._isin import CommunityIsinList


def _settings() -> Any:
    from equicast._config import _catalog as catalog

    return catalog._section("isin", catalog._ISIN)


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


def _normalize_isin(isin: str) -> str:
    """Return the ISIN in upper case.

    Raises:
        ValidationError: If it is not a well-formed ISIN, checksum included.
    """
    from equicast.community._isin import _isin_pattern
    from equicast.errors import ValidationError

    isin = isin.strip().upper()
    if not _isin_pattern().fullmatch(isin) or not _checksum_ok(isin):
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
    from equicast.errors import ValidationError

    settings = _settings()
    max_ticker: int = settings["max_ticker_length"]
    max_exchange: int = settings["max_exchange_length"]
    ticker, exchange = ticker.strip(), exchange.strip()
    if not ticker or len(ticker) > max_ticker:
        raise ValidationError(f"ticker must be between 1 and {max_ticker} characters")
    if len(exchange) > max_exchange:
        raise ValidationError(f"exchange must be at most {max_exchange} characters")
    return ticker, exchange


class IsinStore:
    """Resolve an ISIN through the user's overrides, the community list and the vendor, in order."""

    def __init__(
        self, path: Path | Database | None = None, community: CommunityIsinList | None = None
    ) -> None:
        from equicast._db._database import Database
        from equicast._db._ticker_mappings._isin_overrides import _IsinOverrideRepository
        from equicast.community._isin import CommunityIsinList

        self._overrides = _IsinOverrideRepository(Database.of(path))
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
            ticker, name, exchange, instrument_type, provider, _normalize_isin(isin) if isin else ""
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
        isin = _normalize_isin(isin)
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

    from equicast._config import _catalog as catalog

    settings = _settings()
    ticker, exchange = _clean(ticker, exchange)
    subject = f"{ticker}.{exchange}" if exchange else ticker
    body = (
        catalog._read_template(settings["report_template"])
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
            "labels": settings["issue_label"],
            "body": body,
        }
    )
    return f"{settings['issues_url']}?{query}"


def _cell(value: str) -> str:
    return " ".join(value.replace("|", "/").split()) or "-"
