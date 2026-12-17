"""What the market database says about the website, and so the icon, of a symbol."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.market._db import _MarketDatabase

_CHUNK = 500


class _IconSites:
    """Reads of the instrument table that tie a symbol to the website its icon comes from."""

    _database: _MarketDatabase

    def _icon_sites(self, symbols: Iterable[str]) -> dict[str, str]:
        """Return the stored website of each symbol that has one."""
        from sqlalchemy import select

        from equicast.market._db._models import _InstrumentTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), _CHUNK):
                query = select(T.symbol, T.website).where(
                    T.symbol.in_(wanted[start : start + _CHUNK]),
                    T.website != "",
                    T.domain != "",
                )
                found.update({r.symbol: r.website for r in session.execute(query)})
        return found
