from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import equicast
import pytest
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
    return _sector_allocation({}, SimpleNamespace(pending=False))  # type: ignore[arg-type]


_PRO = {
    "sectors": {
        "effective_number": 1.9,
        "largest": 60.0,
        "largest_name": "Tech",
        "top3_share": 100.0,
    },
    "contributors": [
        {
            "sector": "Tech",
            "contributors": [
                {"symbol": "MSFT", "value": 60.0, "percent": 100.0, "via_fund": False}
            ],
        }
    ],
    "industries": {
        "groups": 1,
        "effective_number": 1.0,
        "largest": 100.0,
        "largest_name": "Software",
        "top3_share": 100.0,
        "sectors": [
            {
                "name": "Tech",
                "value": 60.0,
                "percent": 100.0,
                "industries": [{"name": "Software", "value": 60.0, "percent": 100.0}],
            }
        ],
    },
}


def _license(monkeypatch: pytest.MonkeyPatch, data: dict[str, Any] | None) -> None:
    monkeypatch.setattr(equicast, "diversification_insights", lambda found: data)


def test_free_answer_withholds_the_pro_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    _license(monkeypatch, None)
    answer = _answer(monkeypatch)
    concentration = answer.sector_concentration
    assert (concentration.groups, concentration.label) == (2, "Concentrated")
    assert (concentration.largest, concentration.largest_name) == (None, None)
    assert (concentration.effective_number, concentration.top3_share) == (None, None)
    assert answer.pro_locked
    assert answer.contributors is None
    assert answer.industries is None
    assert "industries" not in answer.sectors[0].model_dump()


def test_pro_fields_come_from_addon(monkeypatch: pytest.MonkeyPatch) -> None:
    _license(monkeypatch, _PRO)
    answer = _answer(monkeypatch)
    assert not answer.pro_locked
    assert answer.sector_concentration.largest == 60.0
    assert answer.contributors is not None
    assert answer.contributors[0].contributors[0].symbol == "MSFT"
    assert answer.industries is not None
    assert answer.industries.concentration.label == "Concentrated"
    assert answer.industries.sectors[0].industries[0].rounded_percent == 100.0


def test_an_answer_of_another_shape_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    _license(monkeypatch, {"sectors": {}})
    assert _answer(monkeypatch).pro_locked


def test_rounded_percents_total_100(monkeypatch: pytest.MonkeyPatch) -> None:
    _license(monkeypatch, None)
    sectors = _answer(monkeypatch).sectors
    assert sum(s.rounded_percent or 0.0 for s in sectors) == pytest.approx(100.0)
