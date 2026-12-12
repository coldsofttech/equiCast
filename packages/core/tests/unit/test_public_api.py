"""Every name a user may import is exported, and loads."""

from __future__ import annotations

import importlib

import pytest

import equicast

PACKAGES = [
    "accounts",
    "choices",
    "community",
    "errors",
    "holdings",
    "imports",
    "market",
    "metrics",
    "models",
    "pies",
    "risk",
    "screener",
    "users",
    "workspace",
]

# What a UI built on core alone imports.
FEATURES = {
    "equicast": [
        "EquiCast",
        "Session",
        "NotLoggedInError",
        "MarketSearch",
        "setup_logging",
    ],
    "equicast.choices": ["CURRENCIES", "ACCOUNT_TYPES", "TRANSACTION_TYPES", "PRICE_PERIODS"],
    "equicast.community": ["ticker_request_url", "isin_report_url"],
    "equicast.imports": [
        "ImportPreview",
        "TradeRow",
        "CorporateAction",
        "MAX_FILE_BYTES",
    ],
    "equicast.market": [
        "MarketSearch",
        "Quote",
        "MarketEvent",
        "Provider",
        "fetch_news_image",
        "domain_of",
    ],
    "equicast.metrics": ["CAGR", "BuySellPressure"],
    "equicast.models": ["TickerMappingRow", "User", "Scope", "Quote"],
    "equicast.pies": ["Point", "build_value_series", "day_change"],
    "equicast.risk": [
        "RiskRating",
        "rate_holding",
        "rate_portfolio",
        "risk_anchor",
        "risk_config",
        "risk_insights",
    ],
    "equicast.screener": [
        "ScreenerStore",
        "ScreenerSync",
        "default_scope",
        "LOOKUPS_PER_SECOND",
        "INSTRUMENT_TYPES",
        "SORT_FIELDS",
    ],
}


@pytest.mark.parametrize("name", PACKAGES)
def test_every_listed_name_loads(name: str) -> None:
    package = importlib.import_module(f"equicast.{name}")
    assert len(set(package.__all__)) == len(package.__all__)
    for export in package.__all__:
        assert getattr(package, export) is not None, export
    assert set(dir(package)) == set(package.__all__)


def test_every_top_level_name_loads() -> None:
    for export in equicast.__all__:
        assert getattr(equicast, export) is not None, export


@pytest.mark.parametrize("module", FEATURES)
def test_the_features_a_ui_needs_are_exported(module: str) -> None:
    package = importlib.import_module(module)
    for export in FEATURES[module]:
        assert export in package.__all__, export
        assert hasattr(package, export), export


def test_an_unknown_name_is_refused() -> None:
    with pytest.raises(AttributeError):
        equicast.models.NoSuchThing  # noqa: B018


def test_the_top_level_exports_are_unchanged_and_include_the_logging_names() -> None:
    for export in ("__version__", "setup_logging", "LOG_LEVELS", "DEFAULT_LOG_LEVEL"):
        assert export in equicast.__all__
