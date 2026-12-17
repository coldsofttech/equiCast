"""Who a security is: its name, exchange, website and domain, kept for a long time."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.market._info._base import _Kept, _symbol

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.market._models import InstrumentDetails


def _details_of(row: Any) -> InstrumentDetails:
    from equicast.market._models import InstrumentDetails

    return InstrumentDetails(
        symbol=row.symbol,
        name=row.name,
        exchange=row.exchange,
        quote_type=row.quote_type,
        isin=row.isin,
        tax_domicile=row.tax_domicile,
        website=row.website,
        market_cap=row.market_cap,
    )


class _InstrumentStore(_Kept):
    """The ``cache_instruments`` table, one row per symbol."""

    def _get(self, symbol: str) -> tuple[InstrumentDetails, bool] | None:
        from equicast.market._db._models import _InstrumentTable

        return self._read(_InstrumentTable, _symbol(symbol), _details_of)

    def _put(self, symbol: str, details: InstrumentDetails) -> None:
        import time

        from equicast.market._db._models import _InstrumentTable
        from equicast.market._icons import domain_of

        now = time.time()
        isin, domicile = details.isin, details.tax_domicile
        if not isin:  # the vendor often has none: keep one an import already saved
            kept = self._get(symbol)
            if kept is not None:
                isin, domicile = kept[0].isin, kept[0].tax_domicile
        self._write(
            _InstrumentTable(
                symbol=_symbol(symbol),
                name=details.name,
                exchange=details.exchange,
                quote_type=details.quote_type,
                isin=isin,
                tax_domicile=domicile,
                website=details.website,
                domain=domain_of(details.website) or "",
                market_cap=details.market_cap,
                fetched_at=now,
                expires_at=now + self._ttls.details,
            )
        )

    def _remember_isins(self, found: Iterable[ImportInstrument]) -> None:
        """Save the ISIN of each found instrument that has none stored yet.

        A symbol with no row gets a minimal one, kept as already expired so the vendor is still
        asked for the rest (website, icon) the next time it is read.
        """
        import time

        from equicast.market._db._models import _InstrumentTable
        from equicast.market._settings import _ISIN_LENGTH

        wanted = {
            _symbol(i.symbol): (i, i.isin.strip().upper())
            for i in found
            if i.symbol and i.isin and len(i.isin.strip()) == _ISIN_LENGTH and i.isin[:2].isalpha()
        }

        def write() -> None:
            now = time.time()
            with self._database.session() as session:
                for symbol, (item, isin) in wanted.items():
                    row = session.get(_InstrumentTable, symbol)
                    if row is None:
                        session.add(
                            _InstrumentTable(
                                symbol=symbol,
                                name=item.name,
                                exchange=item.exchange,
                                quote_type=item.instrument_type.replace(" ", "").upper(),
                                isin=isin,
                                tax_domicile=isin[:2],
                                fetched_at=now,
                                expires_at=now,
                            )
                        )
                    elif not row.isin:
                        row.isin, row.tax_domicile = isin, isin[:2]

        if wanted:
            self._guarded(write)

    def _clear(self) -> None:
        from equicast.market._db._models import _InstrumentTable

        self._wipe(_InstrumentTable)
