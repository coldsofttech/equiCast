"""Tests for the sector, group and class helpers."""

from __future__ import annotations

from equicast._classes import asset_class, cap_band, cap_bands
from equicast.holdings._allocation import by_group, by_sector


def test_by_sector_groups_industries_and_falls_back_to_other() -> None:
    values = {"A": 60.0, "B": 30.0, "C": 10.0, "D": 0.0}
    classes = {"A": ("Tech", "Software"), "B": ("Tech", ""), "C": ("", "")}

    result = by_sector(values, classes)

    assert [s.name for s in result] == ["Tech", "Other"]
    assert result[0].percent == 90.0
    assert [i.name for i in result[0].industries] == ["Software", "Other"]


def test_by_sector_is_empty_without_value() -> None:
    assert by_sector({"A": 0.0}, {}) == []


def test_by_group_ranks_and_counts_missing_as_other() -> None:
    result = by_group({"A": 1.0, "B": 3.0, "C": 2.0}, {"A": "X", "B": "Y"})

    assert [w.name for w in result] == ["Y", "Other", "X"]


def test_by_group_follows_given_order() -> None:
    result = by_group({"A": 1.0, "B": 3.0, "C": 2.0}, {"A": "X", "B": "Y", "C": "Z"}, ["X", "Z"])

    assert [w.name for w in result] == ["X", "Z", "Y"]


def test_by_group_is_empty_without_value() -> None:
    assert by_group({"A": -1.0}, {}) == []


def test_asset_class_names_and_unknown() -> None:
    assert asset_class("equity") != asset_class("nonsense")
    assert asset_class("nonsense") == asset_class("")


def test_cap_bands_end_with_unknown_and_cap_band_resolves() -> None:
    bands = cap_bands()

    assert cap_band(None) == bands[-1]
    assert cap_band(-1) == bands[-1]
    assert cap_band(1e13) == bands[0]
    assert cap_band(0) in bands
