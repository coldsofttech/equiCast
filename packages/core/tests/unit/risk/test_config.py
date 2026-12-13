from __future__ import annotations

import copy
from typing import TYPE_CHECKING

import pytest

from equicast._config import _catalog as catalog
from equicast.risk import risk_config
from equicast.risk._config import _parse

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any


def test_shipped_settings_load() -> None:
    config = risk_config()
    assert [level.level for level in config.levels] == [1, 2, 3, 4, 5, 6, 7]
    assert config.volatility_bounds == (0.5, 5.0, 12.0, 20.0, 30.0, 80.0)
    assert config.drawdown_bounds == (1.0, 5.0, 10.0, 20.0, 35.0, 55.0)
    assert config.min_weeks == 52


@pytest.mark.parametrize(
    "change",
    [
        lambda data: data.pop("history"),
        lambda data: data["levels"].pop(),
        lambda data: data["volatility"].update(upper_bounds=[1, 2, 3]),
        lambda data: data["drawdown"].update(upper_bounds=[1, 5, 5, 20, 35, 55]),
        lambda data: data["history"].update(min_weeks=500),
        lambda data: data["portfolio"].update(min_coverage_percent=101),
        lambda data: data["anchors"]["cash"].update(highest=8),
        lambda data: data["anchors"]["cash"].pop("typical"),
        lambda data: data["types"]["fallback"].update(EQUITY="nothing"),
        lambda data: data["rules"].append({"anchor": "cash"}),
        lambda data: data["rules"][0].update(colour=["red"]),
    ],
)
def test_malformed_settings_are_rejected(change: Callable[[dict[str, Any]], object]) -> None:
    data = copy.deepcopy(catalog._read_toml(catalog._RISK))
    change(data)
    with pytest.raises(ValueError, match="Risk settings"):
        _parse(data)
