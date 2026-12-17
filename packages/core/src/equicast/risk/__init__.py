"""Risk levels from 1 (Minimal) to 7 (Very high), and the settings they are worked out from."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._addons._loader import risk_insights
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
    from equicast.risk._portfolio import rate_portfolio
    from equicast.risk._portfolio_models import PortfolioHolding, PortfolioRisk, RiskPosition
    from equicast.risk._rating import rate_holding

__all__ = [
    "PortfolioHolding",
    "PortfolioRisk",
    "RiskAnchor",
    "RiskConfig",
    "RiskLevel",
    "RiskPosition",
    "RiskRating",
    "RiskRule",
    "RiskSource",
    "rate_holding",
    "rate_portfolio",
    "risk_anchor",
    "risk_config",
    "risk_insights",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "PortfolioHolding": "equicast.risk._portfolio_models",
    "PortfolioRisk": "equicast.risk._portfolio_models",
    "RiskPosition": "equicast.risk._portfolio_models",
    "rate_portfolio": "equicast.risk._portfolio",
    "risk_insights": "equicast._addons._loader",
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
