"""Mapping a broker's tickers to market symbols.

A broker's ticker is its own (``VUSA``, ``RR``, ``BP``), and the same code can mean different
instruments on different exchanges, so it has to be mapped to the symbol the market provider uses
(``VUSA.L``). ``TickerMapper`` resolves each distinct instrument of a file in this order:

1. a mapping the user saved earlier, keyed by broker ticker and ISIN;
2. an ISIN lookup through the market provider, when one is given;
3. a guess from the ticker, the currency and the ISIN's country;
4. none, which leaves the instrument for the user to search for.

A guess is a suggestion. It is saved only once the user confirms an import.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog
from equicast.imports._symbol_guess import _guess, _rank

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from pathlib import Path

    from equicast._db._database import Database
    from equicast._db._ticker_mappings import TickerMappingRow
    from equicast.imports._isin_lookup import _Found, _Search

#: Where a symbol came from.
_SAVED, _ISIN, _TICKER, _NONE = "saved", "isin", "ticker", "none"

_MAPPING = catalog._section("ticker_mapping", catalog._TICKERS)
_MAX_CANDIDATES: int = _MAPPING["max_candidates"]
_SYMBOL_LENGTH: int = _MAPPING["symbol_length"]


@dataclass(frozen=True)
class ImportInstrument:
    """One instrument of a file, and the symbol it is mapped to.

    ``symbol`` is ``None`` when nothing matched. ``match`` says where it came from: ``saved``,
    ``isin``, ``ticker``, ``manual`` or ``none``. ``candidates`` are the other symbols an ISIN
    lookup found, and ``rows`` is how many rows of the file are for it. ``name``,
    ``instrument_type`` and ``exchange`` are what the lookup said of it, or empty without one.
    """

    source_ticker: str
    isin: str | None
    currency: str | None
    symbol: str | None
    match: str
    candidates: list[str] = field(default_factory=list)
    rows: int = 0
    name: str = ""
    instrument_type: str = ""
    exchange: str = ""


def _key(ticker: str, isin: str | None) -> tuple[str, str]:
    return ticker.strip().upper(), (isin or "").strip().upper()


class TickerMapper:
    """Resolve broker tickers to symbols, and keep the user's saved mappings."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db import Database, TickerMappingRepository

        self._repository = TickerMappingRepository(Database.of(path))

    def resolve(
        self,
        user_id: int,
        source: str,
        wanted: Iterable[tuple[str, str | None, str | None]],
        search: _Search | None = None,
        *,
        suggest: bool = True,
        progress: Callable[[str, int, int], None] | None = None,
    ) -> list[ImportInstrument]:
        """Return a symbol for each distinct ``(ticker, isin, currency)``, in the order given.

        ``search`` looks an ISIN up; a lookup that fails leaves the instrument to the guess. With
        ``suggest`` off (a file whose tickers are already market symbols) nothing is looked up or
        guessed: a saved mapping applies, and any other ticker stands for itself. ``progress`` is
        told how many tickers are done before each one. Lookups run in parallel, so ``search`` must
        be safe to call from several threads.
        """
        from equicast.imports._isin_lookup import _by_symbol, _look_up

        saved = self._repository.saved(user_id, source)
        resolved: list[ImportInstrument] = []
        unique: dict[tuple[str, str], tuple[str, str | None, str | None]] = {}
        for item in wanted:
            unique.setdefault(_key(item[0], item[1]), item)
        # A saved symbol is looked up too, for its name.
        wanted_isins = (isin for _, isin, _ in unique.values() if isin and suggest)
        answers = _look_up(wanted_isins, search, len(unique), progress)
        for key, (ticker, isin, currency) in unique.items():
            found = _by_symbol(answers.get(isin or "", []))
            # A mapping saved without an ISIN still applies to a row that has one.
            symbol = saved.get(key) or saved.get((key[0], ""))
            if symbol:
                instrument = ImportInstrument(ticker, isin, currency, symbol, _SAVED)
            elif not suggest:
                instrument = ImportInstrument(ticker, isin, currency, ticker, _TICKER)
            else:
                instrument = self._suggest(ticker, isin, currency, list(found))
            resolved.append(self._named(instrument, found.get(instrument.symbol or "")))
        return resolved

    @staticmethod
    def _named(instrument: ImportInstrument, found: str | _Found | None) -> ImportInstrument:
        if found is None or isinstance(found, str):
            return instrument
        return replace(
            instrument,
            name=found.name,
            instrument_type=found.instrument_type,
            exchange=found.exchange,
        )

    def _suggest(
        self, ticker: str, isin: str | None, currency: str | None, found: list[str]
    ) -> ImportInstrument:
        if found:
            found.sort(key=lambda symbol: _rank(symbol, currency, isin))
            return ImportInstrument(
                ticker, isin, currency, found[0], _ISIN, found[:_MAX_CANDIDATES]
            )
        symbol = _guess(ticker, isin, currency)
        return ImportInstrument(ticker, isin, currency, symbol, _TICKER if symbol else _NONE)

    def save(self, user_id: int, source: str, instruments: Iterable[ImportInstrument]) -> None:
        """Remember each instrument's symbol, so the next import resolves it without asking."""
        self._repository.upsert(user_id, source, self.rows(instruments))

    @staticmethod
    def rows(instruments: Iterable[ImportInstrument]) -> list[tuple[str, str, str, str, str]]:
        """Return the ``(source_ticker, isin, symbol, exchange, currency)`` rows to store."""
        return [
            (i.source_ticker, (i.isin or "").upper(), symbol, "", i.currency or "")
            for i in instruments
            if (symbol := i.symbol)
        ]

    def mappings(self, user_id: int, query: str = "") -> list[TickerMappingRow]:
        """Return the user's saved mappings, optionally only those matching ``query``."""
        return self._repository.for_user(user_id, query)

    def update(self, user_id: int, mapping_id: int, symbol: str) -> TickerMappingRow:
        """Point a saved mapping at another symbol.

        Raises:
            ValidationError: If the symbol is empty or too long.
            UnknownTickerMappingError: If the user has no mapping with this id.
        """
        from equicast.errors import UnknownTickerMappingError, ValidationError

        symbol = symbol.strip()
        if not symbol:
            raise ValidationError("symbol must not be empty")
        if len(symbol) > _SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be at most {_SYMBOL_LENGTH} characters")
        row = self._repository.set_symbol(user_id, mapping_id, symbol)
        if row is None:
            raise UnknownTickerMappingError("mapping not found")
        return row

    def delete(self, user_id: int, mapping_id: int) -> None:
        """Forget a mapping. Holdings already imported are not touched.

        Raises:
            UnknownTickerMappingError: If the user has no mapping with this id.
        """
        from equicast.errors import UnknownTickerMappingError

        if not self._repository.delete(user_id, mapping_id):
            raise UnknownTickerMappingError("mapping not found")
