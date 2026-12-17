"""What a company says about itself: sector, industry, description and officers."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.market._info._base import _Kept, _symbol

if TYPE_CHECKING:
    from equicast.market._models import CompanyProfile


def _profile_of(row: Any) -> CompanyProfile:
    import json

    from equicast.market._models import CompanyProfile, Officer

    return CompanyProfile(
        description=row.description,
        sector=row.sector,
        industry=row.industry,
        website=row.website,
        address=row.address,
        country=row.country,
        region=row.region,
        employees=row.employees,
        first_trade_date=row.first_trade_date,
        ceos=tuple(Officer(o["name"], o["role"]) for o in json.loads(row.officers)),
    )


class _ProfileStore(_Kept):
    """The ``cache_profiles`` table, one row per symbol."""

    def _get(self, symbol: str) -> tuple[CompanyProfile, bool] | None:
        from equicast.market._db._models import _ProfileTable

        return self._read(_ProfileTable, _symbol(symbol), _profile_of)

    def _put(self, symbol: str, profile: CompanyProfile) -> None:
        import json
        import time

        from equicast.market._db._models import _ProfileTable

        now = time.time()
        self._write(
            _ProfileTable(
                symbol=_symbol(symbol),
                description=profile.description,
                sector=profile.sector,
                industry=profile.industry,
                website=profile.website,
                address=profile.address,
                country=profile.country,
                region=profile.region,
                employees=profile.employees,
                first_trade_date=profile.first_trade_date,
                officers=json.dumps([{"name": o.name, "role": o.role} for o in profile.ceos]),
                fetched_at=now,
                expires_at=now + self._ttls.profile,
            )
        )

    def _clear(self) -> None:
        from equicast.market._db._models import _ProfileTable

        self._wipe(_ProfileTable)
