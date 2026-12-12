"""Risk levels from 1 (Minimal) to 7 (Very high), and the settings they are worked out from."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.risk._anchors import risk_anchor
    from equicast.risk._config import risk_config
    from equicast.risk._models import (
        RiskAnchor,
        RiskConfig,
        RiskLevel,
        RiskRating,
        RiskRule,
        RiskSource,
    )
    from equicast.risk._rating import rate_holding

__all__ = [
    "RiskAnchor",
    "RiskConfig",
    "RiskLevel",
    "RiskRating",
    "RiskRule",
    "RiskSource",
    "rate_holding",
    "risk_anchor",
    "risk_config",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "RiskAnchor": "equicast.risk._models",
    "RiskConfig": "equicast.risk._models",
    "RiskLevel": "equicast.risk._models",
    "RiskRating": "equicast.risk._models",
    "RiskRule": "equicast.risk._models",
    "RiskSource": "equicast.risk._models",
    "rate_holding": "equicast.risk._rating",
    "risk_anchor": "equicast.risk._anchors",
    "risk_config": "equicast.risk._config",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
