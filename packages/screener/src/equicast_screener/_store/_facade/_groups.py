"""The values to filter by, and what a scope covers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_screener._store._facade._connection import _Connection

if TYPE_CHECKING:
    from equicast_screener._models import (
        Scope,
        ScopeImpact,
        ScopeOptions,
    )


class _Groups(_Connection):
    """The values to filter by, and what a scope covers."""

    def exchanges(self, instrument_type: str, region: str | None = None) -> list[tuple[str, int]]:
        """Return the exchanges of a type's securities with figures and how many each has."""
        from equicast_screener._store._read._groups import _exchanges

        with self._connect() as db:
            return _exchanges(db, instrument_type, region)

    def sectors(self, instrument_type: str) -> list[tuple[str, int]]:
        """Return the sectors of a type's securities with figures and how many each has."""
        from equicast_screener._store._read._groups import _sectors

        with self._connect() as db:
            return _sectors(db, instrument_type)

    def industries(self, instrument_type: str, sector: str | None = None) -> list[tuple[str, int]]:
        """Return the industries of a type's securities, in one sector when given."""
        from equicast_screener._store._read._groups import _industries

        with self._connect() as db:
            return _industries(db, instrument_type, sector)

    def families(self, instrument_type: str) -> list[tuple[str, int]]:
        """Return the fund families of a type's securities with figures and how many each has."""
        from equicast_screener._store._read._groups import _families

        with self._connect() as db:
            return _families(db, instrument_type)

    def categories(self, instrument_type: str) -> list[tuple[str, int]]:
        """Return the fund categories of a type's securities with figures and how many each has."""
        from equicast_screener._store._read._groups import _categories

        with self._connect() as db:
            return _categories(db, instrument_type)

    def _scope_symbols(self, scope: Scope, *, ready_only: bool = False) -> set[str] | None:
        """Return the symbols a scope covers, or ``None`` when it covers every security.

        Raises:
            InvalidScopeError: If a rule has a field the Screener does not offer or no values.
        """
        from equicast_screener._store._read._scope import _scope_symbols
        from equicast_screener._store._rules._validation import _validate_scope

        _validate_scope(scope)
        with self._connect() as db:
            return _scope_symbols(db, scope, ready_only=ready_only)

    def scope_impact(self, scope: Scope) -> ScopeImpact:
        """Return how many securities a scope covers and how many of those are still to look up.

        Raises:
            InvalidScopeError: If a rule has a field the Screener does not offer or no values.
        """
        from equicast_screener._store._read._scope import _impact
        from equicast_screener._store._rules._validation import _validate_scope

        _validate_scope(scope)
        with self._connect() as db:
            return _impact(db, scope)

    def scope_options(self) -> ScopeOptions:
        """Return what each scope rule can be set to, with how many securities have it."""
        from equicast_screener._store._read._scope import _options

        with self._connect() as db:
            return _options(db)
