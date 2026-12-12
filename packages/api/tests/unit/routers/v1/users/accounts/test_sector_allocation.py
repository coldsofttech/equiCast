from __future__ import annotations

from typing import Any

import pytest

import equicast
from equicast import Coverage, Diversification, SectorWeight, Weight
from equicast_api._routers._v1._users._accounts._sector_allocation import _sector_allocation


def _found() -> Diversification:
    sectors = [
        SectorWeight("Tech", 60.0, 60.0, [Weight("Software", 60.0, 100.0)]),
        SectorWeight("Energy", 40.0, 40.0, [Weight("Oil", 40.0, 100.0)]),
    ]
    return Diversification(100.0, sectors, [], [], Coverage(direct=100.0))


def _answer(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr(equicast, "diversify", lambda values, market: _found())
    return _sector_allocation({}, None)  # type: ignore[arg-type]


def test_free_measures_and_label(monkeypatch: pytest.MonkeyPatch) -> None:
    answer = _answer(monkeypatch)
    concentration = answer.sector_concentration
    assert (concentration.groups, concentration.largest, concentration.label) == (
        2,
        60.0,
        "Concentrated",
    )
    assert answer.industry_concentration.groups == 2


def test_pro_measures_absent_without_addon(monkeypatch: pytest.MonkeyPatch) -> None:
    concentration = _answer(monkeypatch).sector_concentration
    assert concentration.effective_number is None
    assert concentration.top3_share is None


def test_pro_measures_come_from_addon(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        equicast,
        "concentration_measures",
        lambda percents: {"effective_number": 1.9, "top3_share": 100.0},
    )
    concentration = _answer(monkeypatch).sector_concentration
    assert (concentration.effective_number, concentration.top3_share) == (1.9, 100.0)


def test_rounded_percents_total_100(monkeypatch: pytest.MonkeyPatch) -> None:
    sectors = _answer(monkeypatch).sectors
    assert sum(s.rounded_percent for s in sectors) == pytest.approx(100.0)
