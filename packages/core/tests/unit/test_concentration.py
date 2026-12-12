from __future__ import annotations

import pytest

from equicast import (
    Coverage,
    Diversification,
    SectorWeight,
    Weight,
    concentrate,
    concentration_measures,
    label_for,
    rounded_percents,
)


def _found(sectors: dict[str, float]) -> Diversification:
    whole = sum(sectors.values())
    return Diversification(
        total=whole,
        sectors=[
            SectorWeight(n, v, v / whole * 100, [Weight("Software", v, 100.0)])
            for n, v in sectors.items()
        ],
        buckets=[],
        unclassified=[],
        coverage=Coverage(direct=100.0),
    )


def test_one_sector_is_fully_concentrated() -> None:
    sectors, _ = concentrate(_found({"Tech": 10.0}))
    assert (sectors.groups, sectors.largest, sectors.label) == (1, 100.0, "Concentrated")


def test_ten_equal_sectors_are_well_spread() -> None:
    sectors, _ = concentrate(_found({f"S{i}": 1.0 for i in range(10)}))
    assert sectors.groups == 10
    assert sectors.largest == pytest.approx(10.0)
    assert sectors.label == "Well spread"


def test_even_split_of_two_is_concentrated_by_group_count() -> None:
    sectors, _ = concentrate(_found({"A": 1.0, "B": 1.0}))
    assert (sectors.largest, sectors.label) == (50.0, "Concentrated")


def test_in_between_is_moderate() -> None:
    assert label_for(30.0, 4) == "Moderate"
    assert label_for(24.0, 5) == "Moderate"


def test_no_groups_has_no_label() -> None:
    assert label_for(0.0, 0) is None


def test_label_changes_only_through_config(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast._config import _catalog as catalog

    assert label_for(30.0, 4) == "Moderate"
    real = catalog._section

    def section(name: str, file: str) -> object:
        found = real(name, file)
        if name == "label":
            return {**found, "concentrated_min_largest": 30}
        return found

    monkeypatch.setattr(catalog, "_section", section)
    assert label_for(30.0, 4) == "Concentrated"


def test_rounded_percents_add_up() -> None:
    assert sum(rounded_percents([100 / 3] * 3, 1)) == pytest.approx(100.0)
    assert rounded_percents([33.34, 33.33, 33.33], 0) == [34.0, 33.0, 33.0]


def test_industries_count_direct_holdings() -> None:
    _, industries = concentrate(_found({"Tech": 1.0}))
    assert industries.groups == 1


def test_measures_absent_without_addon() -> None:
    assert concentration_measures([50.0, 50.0]) is None
